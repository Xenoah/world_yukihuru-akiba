"""Compare actual HLSL vertex results against the source motion curves.

Uses desktop GL transform feedback, capturing the same world positions consumed
by City.shader. Requires the external rendering dependencies of unity_render.py.
"""
from pathlib import Path
import argparse,json,os,sys,tempfile,hashlib,math
import numpy as np
import moderngl as gl
sys.dont_write_bytecode=True
from unity_render import CITY,ROOT,REPORT,docs,read_mesh,transpile,floats
from mobility import walk,travel

def expected(w,data,t):
    source=data[:,[0,2,1]].astype('f8')
    if w is None:
        dx=travel(t)
        return source+[dx,-.103*dx,0.]
    point,heading,swing=walk(w,t)
    shift=heading-w['heading']
    local=source-np.asarray(w['start'])
    local[:,2]-=data[:,12]
    axis=np.array([-math.sin(w['heading']),math.cos(w['heading']),0.])
    a=data[:,13:14].astype('f8')*swing
    # Rodrigues rotation of each group about its own transverse joint axis.
    local=local*np.cos(a)+np.cross(axis,local)*np.sin(a)+np.outer(local@axis,axis)*(1-np.cos(a))
    c,s=math.cos(shift),math.sin(shift)
    local=local@np.array([[c,s,0],[-s,c,0],[0,0,1]])
    local[:,2]+=data[:,12]
    return local+point

def check_marquee(ctx,vertex,data,phases):
    # Read actual vertex alpha through a second transform feedback program.
    # Include normal UVs and a deliberately invalid Y to check the gate.
    samples=data.copy()
    controls=samples[:2].copy()
    controls[0,6:8]=[0.,1.]
    controls[1,7]=0.
    rows=np.concatenate((samples,controls))
    program=ctx.program(vertex_shader=vertex,varyings=['_entryPointOutput_tint'])
    params={key.split('.')[-1]:program[key] for key in program}
    source=ctx.buffer(rows.tobytes())
    vao=ctx.vertex_array(program,[(source,'24x 2f 4f','v_uv','v_tint')])
    capture=ctx.buffer(reserve=len(rows)*16)
    worst=0.
    for i in range(41):
        t=i*.125
        params['_InspectionTime'].value=t if i%2 else -1.
        params['_Time'].value=(t/20.,t,t*2.,t*3.)
        for mode in (0,1,6):
            params['_Mode'].value=mode
            vao.transform(capture,vertices=len(rows),mode=gl.POINTS)
            got=np.frombuffer(capture.read(),dtype='f4').reshape(-1,4)[:,3]
            expected=rows[:,11].astype('f8')
            if mode==0:expected[:-2]*=.62+.95*np.maximum(0.,np.cos(6.283185*(phases-t/5.)))**6
            delta=float(np.max(np.abs(got-expected)))
            worst=max(worst,delta)
            assert delta<.0001,(mode,t,delta)
    vao.release();capture.release();source.release();program.release()
    return dict(poses=41,periodSeconds=5,phases=len(phases),modes=[0,1,6],maxEmissionError=worst)

def run(args):
    os.environ.setdefault('MESA_SHADER_CACHE_DISABLE','true')
    ctx=gl.create_standalone_context(require=430,backend='egl')
    ctx.simple_framebuffer((1,1)).use()
    shader=CITY/'Shaders/City.shader'
    with tempfile.TemporaryDirectory(prefix='night-motion-') as tmp:
        vertex=transpile(shader,'vert',args,Path(tmp))
    program=ctx.program(vertex_shader=vertex,varyings=['_entryPointOutput_world'])
    params={key.split('.')[-1]:program[key] for key in program}
    for key in ('unity_MatrixVP','unity_ObjectToWorld','unity_WorldToObject'):
        if key in params:params[key].write(np.eye(4,dtype='f4').tobytes())
    d=json.loads((ROOT/'art/city.json').read_bytes())
    specs={s['name']:s for s in d['walkers']}
    assembly=json.loads((REPORT/'assembly.json').read_bytes())
    result={'source':'HLSL translated to SPIR-V then GLSL. World-space output captured via transform feedback. Unity import and runtime not tested.',
            'renderer':ctx.info['GL_RENDERER'],'shaderSHA256':hashlib.sha256(shader.read_bytes()).hexdigest(),'actors':[]}
    for entry in assembly['groups']:
        name=entry['material']
        if name=='solid' and any(d['meshes'][i]['name']=='GlowRun_solid' for i in entry['sourceIndices']):
            raw,_=read_mesh(CITY/'Meshes'/(entry['name']+'.asset'))
            lamps=raw[(raw[:,6]<=-5)&(raw[:,6]>=-6)&(raw[:,7]==1)]
            phases,index=np.unique(-5.-lamps[:,6].astype('f8'),return_index=True)
            assert len(phases)>1
            result['marquee']=check_marquee(ctx,vertex,lamps[index],phases)
        if name!='train' and name not in specs:continue
        mesh=CITY/'Meshes'/(entry['name']+'.asset')
        data,_=read_mesh(mesh)
        spec=specs.get(name)
        if spec is None:
            data=data[::max(1,len(data)//1200)]
            data=np.pad(data,((0,0),(0,2)))
            times=[t*.25 for t in range(241)]
        else:
            assert len(np.unique(data[:,13]))==5
            half=spec['travel']+spec['pause']
            times=[(x-spec['phase'])%(half*2) for x in (
                0,spec['travel']/(4*spec['steps']),spec['travel']*.457,spec['travel'],
                half-spec['pause']*.7,half-spec['pause']*.25,half,
                half+spec['travel']*.617,half+spec['travel'],half*2-spec['pause']*.66)]
        m=docs(CITY/'Materials'/(name+'.mat'))[2100000]['Material']['m_SavedProperties']
        for pair in m['m_Colors']:
            for k,v in pair.items():
                if k in params:params[k].value=floats(v)
        for pair in m['m_Floats']:
            for k,v in pair.items():
                if k in params:params[k].value=v
        source=ctx.buffer(data.tobytes())
        vao=ctx.vertex_array(program,[(source,'3f 36x 2f','v_vertex','v_joint')])
        capture=ctx.buffer(reserve=len(data)*12)
        worst=0.;stopped=[]
        for i,t in enumerate(times):
            # Exercise both audio sample overrides and elapsed shader time.
            params['_InspectionTime'].value=t if i%2 else -1.
            params['_Time'].value=(t/20.,t,t*2.,t*3.)
            vao.transform(capture,vertices=len(data),mode=gl.POINTS)
            got=np.frombuffer(capture.read(),dtype='f4').reshape(-1,3)[:,[0,2,1]]
            assert np.isfinite(got).all()
            delta=float(np.max(np.linalg.norm(got-expected(spec,data,t),axis=1)))
            worst=max(worst,delta)
            assert delta<.001,(name,t,delta,got[0],expected(spec,data,t)[0])
            if name=='train' and 36<=t<=44:stopped.append(got)
        if name=='train':
            assert len(stopped)==33 and all(np.array_equal(p,stopped[0]) for p in stopped)
            result['identicalDwellPoses']=len(stopped)
        result['actors'].append(dict(name=name,verticesPerPose=len(data),samples=len(times),maxDistanceM=worst))
        vao.release();capture.release();source.release()
    assert len(result['actors'])==1+len(specs)
    result['testedPositions']=sum(a['verticesPerPose']*a['samples'] for a in result['actors'])
    result['maxDistanceM']=max(a['maxDistanceM'] for a in result['actors'])
    print('Compared',result['testedPositions'],'positions. Max error (m)',result['maxDistanceM'])
    (REPORT/'kinematics.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compiler',default='glslangValidator')
    p.add_argument('--cross',default='spirv-cross')
    p.add_argument('--editor-data',required=True,type=Path)
    run(p.parse_args())
