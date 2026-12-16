"""External reference renderer of decoded Unity assets + actual HLSL through SPIR-V.
Not captured in the Unity Editor. Input meshes are Unity YAML, not art/city.bin.
Requires Python, numpy, Pillow, PyYAML, moderngl, EGL, glslangValidator, spirv-cross,
and the CGIncludes in the supported editor. ShaderLab state and VR display are not tested.
"""
import sys, os, re, json, tempfile, argparse, subprocess, math, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
from unity_verify import read_mesh,docs,metadata,CITY,ROOT,REPORT
from PIL import Image
import numpy as np
import moderngl as gl

def enable_reversed_depth(context,fbo,samples):
    """Use the same depth range as D3D11 for closely spaced sign faces.

    D3D11 supplies clip Z in [0,W]. OpenGL's default [-W,W] loses the low
    depth values that make reversed-Z accurate at the horizon. Core GL 4.5
    explicitly exposes the D3D convention and float32 depth storage.
    """
    import ctypes,ctypes.util
    if context.version_code<450:return False
    library=ctypes.util.find_library('GL')
    if not library:return False
    api=ctypes.CDLL(library)
    if not hasattr(api,'glClipControl'):return False
    api.glClipControl(0x8CA1,0x935F)  # GL_LOWER_LEFT, GL_ZERO_TO_ONE
    api.glBindRenderbuffer(0x8D41,fbo.depth_attachment.glo)
    api.glRenderbufferStorageMultisample(0x8D41,samples,0x8CAC,*fbo.size)  # GL_DEPTH_COMPONENT32F
    api.glBindRenderbuffer(0x8D41,0)
    if context.error!='GL_NO_ERROR' or api.glCheckFramebufferStatus(0x8D40)!=0x8CD5:
        raise RuntimeError('Could not create a float32 depth framebuffer')
    return True

def mesh_bounds(path):
    text=path.read_text().split('m_LocalAABB:',1)[1]
    vec=np.asarray([float(v) for v in re.findall(r'[xyz]: ([-+e.0-9]+)',text)[:6]])
    center,extent=vec[:3],vec[3:]
    corners=np.asarray([[a,b,c] for a in (-1,1) for b in (-1,1) for c in (-1,1)])
    return np.c_[center+corners*extent,np.ones(8)],center

def visible(bounds,vp):
    if bounds is None:return True
    clip=bounds@vp.T
    w=clip[:,3:]
    return not (np.any((clip[:,:3]>w).all(axis=0)) or np.any((clip[:,:3]<-w).all(axis=0)) or (clip[:,2]<0).all())

def transpile(path,stage,args,tmp):
    source=path.read_text().split('CGPROGRAM',1)[1].split('ENDCG',1)[0]
    prefix=['SHADER_TARGET 35','UNITY_VERSION 2022322','SHADER_API_D3D11 1','FOG_EXP2 1',
            'UNITY_PASS_FORWARDBASE 1','SHADER_STAGE_'+('VERTEX' if stage=='vert' else 'FRAGMENT')+' 1']
    code=''.join('#define '+macro+'\n' for macro in prefix)+'#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n'+source
    inp=tmp/'program.hlsl';inp.write_text(code);output=tmp/'shader.spv'
    subprocess.run([args.compiler,'-D','-V','--auto-map-bindings','--auto-map-locations','--hlsl-dx9-compatible',
                    '-S',stage,'-e',stage,'-I'+str(args.editor_data/'CGIncludes'),'-o',str(output),str(inp)],check=True,stdout=subprocess.PIPE)
    program=subprocess.check_output([args.cross,str(output),'--version','430','--glsl-emit-ubo-as-plain-uniforms'],text=True)
    # Numeric constant-buffer names are local to each stage. Avoid unintentional aliasing on link.
    for u in re.findall(r'uniform \w+ (_\d+);',program):
        program=re.sub(r'\b'+u+r'\b',stage+u,program)
    return program

def floats(v):return [v[k] for k in 'rgba']
def matrix(camera,target,width,height,fov):
    eye=np.asarray(camera)[[0,2,1]].astype(float)
    center=np.asarray(target)[[0,2,1]].astype(float)
    unit=lambda a:a/np.linalg.norm(a)
    f=unit(center-eye);right=unit(np.cross([0,1,0],f));up=unit(np.cross(f,right))
    view=np.eye(4);view[:3,:3]=[right,up,-f]
    view[:3,3]=-view[:3,:3]@eye
    near=.045;far=390
    h=1/math.tan(math.radians(fov*.5))
    proj=np.array([[h*height/width,0,0,0],[0,h,0,0],[0,0,near/(far-near),near*far/(far-near)],[0,0,-1,0.]])
    return eye,view,proj

def main(args):
    os.environ.setdefault('MESA_SHADER_CACHE_DISABLE','true')
    ctx=gl.create_standalone_context(require=430,backend='egl')
    W,H=args.width,round(args.width*9/16)
    if args.samples>ctx.max_samples:raise RuntimeError('Requested sample count exceeds EGL capabilities')
    fb=ctx.framebuffer(color_attachments=[ctx.texture((W,H),4,dtype='f2',samples=args.samples)],depth_attachment=ctx.depth_renderbuffer((W,H),samples=args.samples))
    resolved=ctx.framebuffer(color_attachments=[ctx.texture((W,H),4,dtype='f2')]) if args.samples else fb
    fb.use()
    depth32=enable_reversed_depth(ctx,fb,args.samples)
    objects=docs(CITY/'Scenes/City.unity')
    guids={metadata(p):p.with_suffix('') for p in CITY.rglob('*.meta')}
    mats={}
    for path in (CITY/'Materials').glob('*.mat'):
        m=docs(path)[2100000]['Material']
        props=m['m_SavedProperties']
        pd={}
        for ent in props['m_Floats']:pd.update(ent)
        for ent in props['m_Colors']:pd.update({k:floats(v) for k,v in ent.items()})
        for ent in props['m_TexEnvs']:
            for k,v in ent.items():pd[k]=guids[v['m_Texture']['guid']].stem
        mats[path.stem]=(guids[m['m_Shader']['guid']].stem,pd)
    textures={}
    for p in [*list((CITY/'Textures').glob('*.png')),*list((CITY/'Lighting').glob('*.png'))]:
        pic=Image.open(p).convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        texture=ctx.texture(pic.size,4,pic.tobytes(),internal_format=(0x8058 if p.stem in ('Spill','Upper') else 0x8C43))
        texture.build_mipmaps();texture.repeat_x=texture.repeat_y=p.stem=='Asphalt'
        texture.anisotropy=4
        textures[p.stem]=texture
    programs={}
    with tempfile.TemporaryDirectory(prefix='district-shader-') as temp:
        for path in (CITY/'Shaders').glob('*.shader'):
            programs[path.stem]=ctx.program(vertex_shader=transpile(path,'vert',args,Path(temp)),fragment_shader=transpile(path,'frag',args,Path(temp)))
    batches=[]
    for node in objects.values():
        if 'MeshFilter' not in node:continue
        mf=node['MeshFilter']
        go=objects[mf['m_GameObject']['fileID']]['GameObject']
        components=[objects[ref['component']['fileID']] for ref in go['m_Component']]
        mat=next(c['MeshRenderer']['m_Materials'][0] for c in components if 'MeshRenderer' in c)
        name=guids[mat['guid']].stem
        shader=mats[name][0];prog=programs[shader]
        path=guids[mf['m_Mesh']['guid']]
        buf,indices=read_mesh(path)
        names=('v_vertex','v_uv','v_seed') if shader=='Flurry' else ('v_vertex','v_normal','v_uv','v_tint')
        fmt='3f 2f 4f' if shader=='Flurry' else '3f 3f 2f 4f'
        if shader=='City' and buf.shape[1]==14:
            names+=('v_joint',)
            fmt+=' 2f'
        if shader=='WetPrint':
            names+=('v_artBounds',)
            fmt+=' 4f'
        vao=ctx.vertex_array(prog,[(ctx.buffer(buf.tobytes()),fmt,*names)],ctx.buffer(indices.tobytes()),index_element_size=indices.dtype.itemsize)
        bounds,center=mesh_bounds(path)
        batches.append((name,vao,center,bounds,len(indices)))
    sky=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],'f4')
    corners=[(0,1,2,3),(4,5,6,7),(0,4,7,3),(1,5,6,2),(0,4,5,1),(2,6,7,3)]
    ix=np.array([[a,b,c,a,c,d] for a,b,c,d in corners],'u2')
    if 'overcast' in mats:
        vao=ctx.vertex_array(programs['Overcast'],[(ctx.buffer(sky.tobytes()),'3f','v_vertex')],ctx.buffer(ix.tobytes()),index_element_size=2)
        batches.append(('overcast',vao,np.zeros(3),None,12))
    waypoints=CITY/'Editor/Waypoints.json'
    views=[]
    for spot in json.loads(waypoints.read_text(encoding='utf8'))['views']:
        views.append(dict(name=spot['name'],eye=[spot['eye'][k] for k in 'xzy'],target=[spot['target'][k] for k in 'xzy'],
                          time=spot['seconds'],floor=spot['floor'],fov=spot['fov']))
    report={'source':'Serialized native Mesh + .mat + actual HLSL via glslang SPIR-V / SPIRV-Cross / EGL',
            'renderer':ctx.info['GL_RENDERER'],'unityEditor':False,'stereo':False,'zeroToOneFloatDepth':depth32,'views':[],
            'msaa':args.samples,'sceneSHA256':hashlib.sha256((CITY/'Scenes/City.unity').read_bytes()).hexdigest(),
            'sourceSHA256':json.loads((REPORT/'assembly.json').read_text())['stats']['sourceSHA256'],
            'waypointsSHA256':hashlib.sha256(waypoints.read_bytes()).hexdigest(),
            'shaderSHA256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((CITY/'Shaders').glob('*.shader'))},
            'limitations':'External camera, linear texture decode from source PNG without BC7, approximated fog/queue and sampler state; no avatars, SDK or Unity runtime.'}
    env=objects[2]['RenderSettings'];fog=np.power(np.array(floats(env['m_FogColor'])),2.2)
    def draw(view,stamp):
        eye,V,P=matrix(view['eye'],view['target'],W,H,view.get('fov',64))
        uniforms={'unity_ObjectToWorld':np.eye(4),'unity_WorldToObject':np.eye(4),'unity_MatrixVP':P@V,
                  'unity_MatrixV':V,'glstate_matrix_projection':P,'_Time':(stamp/20,stamp,stamp*2,stamp*3),
                  '_WorldSpaceCameraPos':tuple(eye),'_ProjectionParams':(1,.045,390,1/390),
                  'unity_FogColor':tuple(fog),'unity_FogParams':(env['m_FogDensity']*1.2011224,0,0,0)}
        def setvalues(prog,values):
            for key in prog:
                name=key.split('.')[-1]
                if name not in values:continue
                val=values[name]
                if isinstance(val,np.ndarray):prog[key].write(val.astype('f4').tobytes())
                elif isinstance(val,str):
                    unit={'_Field':1,'_Grain':1,'_UpperField':2}.get(name,0)
                    textures[val].use(unit);prog[key].value=unit
                else:prog[key].value=val
        for prog in programs.values():setvalues(prog,uniforms)
        if 'Overcast' in programs:
            R=V.copy();R[:3,3]=0
            setvalues(programs['Overcast'],{'unity_MatrixVP':P@R})
        fb.depth_mask=True;ctx.enable_only(gl.DEPTH_TEST);ctx.depth_func='>'
        fb.clear(*fog[:3],1,depth=0)
        def sort(batch):
            name,vao,mid,bounds,total=batch
            order={'overcast':-1,'reflection':.5,'glass':1,'halo':2,'flurry':3}.get(name,0)
            return (order,np.linalg.norm(mid-eye)*(-1 if order>0 else 1))
        submitted=0;faces=0
        VP=P@V
        for name,vao,mid,bounds,total in sorted(batches,key=sort):
            if not visible(bounds,VP):continue
            shader,props=mats[name];prog=programs[shader]
            if shader=='City':
                fb.depth_mask=True;ctx.enable_only(gl.DEPTH_TEST)
                textures[props.get('_MainTex','Print')].use(0)
            elif shader=='Overcast':
                fb.depth_mask=False;ctx.enable_only(0)
            else:
                fb.depth_mask=False;ctx.enable_only(gl.DEPTH_TEST|gl.BLEND)
                ctx.blend_func=(gl.SRC_ALPHA,gl.ONE if name in ('halo','reflection') else gl.ONE_MINUS_SRC_ALPHA)
            setvalues(prog,props)
            vao.render()
            submitted+=1;faces+=total
        if args.samples:ctx.copy_framebuffer(resolved,fb)
        pixels=np.frombuffer(resolved.read(components=3,dtype='f4'),np.float32).reshape(H,W,3)[::-1]
        assert np.isfinite(pixels).all()
        s=np.clip(pixels,0,1)
        return np.rint(np.where(s<.0031308,s*12.92,1.055*s**(1/2.4)-.055)*255).astype('u1'),submitted,faces
    args.output.mkdir(parents=True,exist_ok=True)
    for node in objects.values():
        if 'Camera' not in node:continue
        go=objects[node['Camera']['m_GameObject']['fileID']]['GameObject']
        tr=objects[go['m_Component'][0]['component']['fileID']]['Transform']
        loc=tr['m_LocalPosition'];q=tr['m_LocalRotation']
        eye=[loc['x'],loc['z'],loc['y']];a=2*math.atan2(q['y'],q['w'])
        views.append(dict(name='出現位置',eye=eye,target=[eye[0]+10*math.sin(a),eye[1]+10*math.cos(a),eye[2]],fov=node['Camera']['field of view']))
    guide=json.loads((REPORT/'decoded-scene.json').read_text())['guide']
    x,y,z=guide['centerUnity'];nx,ny,nz=guide['unitNormal']
    views.append(dict(name='案内板 1 m',eye=[x+nx,z+nz,1.60],target=[x,z,y],fov=76))
    if args.movie:
        import shutil
        if not shutil.which('ffmpeg'):raise RuntimeError('Movie output requires ffmpeg')
        if W%2 or H%2:raise ValueError('Even frame dimensions required')
        fps=24
        view=views[args.movie_view-1]
        start=args.time if args.time is not None else view.get('time',18)-4.
        args.movie.parent.mkdir(parents=True,exist_ok=True)
        duration=8
        with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
                 '-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p',
                 '-movflags','+faststart',str(args.movie)],stdin=subprocess.PIPE) as proc:
            for frame in range(duration*fps):
                rgb,_,_=draw(view,start+frame/fps)
                proc.stdin.write(rgb.tobytes())
                if frame%fps==0:print('seconds rendered',frame//fps,flush=True)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('Video encoding failed')
        report['movie']=dict(name=view['name'],eye=view['eye'],target=view['target'],frameRate=fps,start=start,duration=duration,width=W,height=H,file=args.movie.name,audio=False)
        args.movie.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        return
    for idx,view in enumerate(views):
        if args.only and idx not in args.only:continue
        seconds=args.time if args.time is not None else view.get('time',18)
        rgb,submitted,faces=draw(view,seconds)
        p=args.output/('View%02d.jpg'%(idx+1))
        Image.fromarray(rgb).save(p,quality=95,subsampling=0)
        stats=dict(name=view['name'],eye=view['eye'],target=view['target'],floor=view.get('floor',0),verticalFov=view.get('fov',64),seconds=seconds,file=p.name,width=W,height=H,
                   mean=float(rgb.mean()),std=float(rgb.std()),externalRendererBatches=submitted,externalSubmittedTriangles=faces)
        print(stats,flush=True)
        report['views'].append(stats)
    (args.output/'render.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--compiler',default='glslangValidator')
    parser.add_argument('--cross',default='spirv-cross')
    parser.add_argument('--editor-data',type=Path,required=True)
    parser.add_argument('--width',type=int,default=1280)
    parser.add_argument('--time',type=float,help='Override the authored time for every selected view')
    parser.add_argument('--samples',type=int,choices=[0,2,4,8],default=0)
    parser.add_argument('--movie',type=Path,help='Save a silent eight-second moving train proof instead of the stills')
    parser.add_argument('--movie-view',type=int,default=2,help='One-based camera number, matching the ViewNN.jpg stills')
    parser.add_argument('--output',type=Path,default=REPORT/'VisualProof')
    parser.add_argument('--only',type=int,nargs='+')
    main(parser.parse_args())

