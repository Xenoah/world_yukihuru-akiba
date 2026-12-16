"""Check the packaged r7 motion stream via WebGL2 transform feedback.
Requires NumPy, Playwright and Chromium. No server, GPU or Unity required.
"""
import argparse, base64, hashlib, json, re, shutil, textwrap
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RUN = r"""([motion,bytes])=>{
const gl=document.createElement('canvas').getContext('webgl2');
const ext=gl.getExtension('WEBGL_debug_renderer_info');
const info=gl.getParameter(ext?ext.UNMASKED_RENDERER_WEBGL:gl.RENDERER);
const program=gl.createProgram();
function stage(type,source){
  let s=gl.createShader(type);
  gl.shaderSource(s,'#version 300 es\nprecision highp float;\n'+source);
  gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
  gl.attachShader(program,s);
}
stage(gl.VERTEX_SHADER,motion+`
  in vec3 rest, settings;
  in vec2 joint;
  in vec4 origin, delta, gait, feet;
  uniform vec2 camera;
  out vec4 trace, samplePose;
  void main(){
    vec3 r=rootAt(origin,delta,gait,settings.x);
    vec3 p=pose(rest,origin,delta,gait,joint,settings.x,r);
    trace=vec4(r,visibility(r,feet,settings.y,settings.z));
    samplePose=vec4(p,threshold(rest));
    gl_Position=vec4(camera.x*(p.x-camera.y),p.yz,1.);
  }`);
stage(gl.FRAGMENT_SHADER,'out vec4 col;void main(){col=vec4(1.);}');
gl.transformFeedbackVaryings(program,['trace','samplePose'],gl.INTERLEAVED_ATTRIBS);
gl.linkProgram(program);
if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
gl.useProgram(program);
const raw=Uint8Array.from(atob(bytes),c=>c.charCodeAt(0));
const count=raw.length/96;
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER,raw,gl.STATIC_DRAW);
let offset=0;
for(const [key,n] of Object.entries({rest:3,joint:2,origin:4,delta:4,gait:4,feet:4,settings:3})){
  let loc=gl.getAttribLocation(program,key);
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc,n,gl.FLOAT,false,96,offset);
  offset+=4*n;
}
const target=gl.TRANSFORM_FEEDBACK_BUFFER,buf=gl.createBuffer();
gl.bindBufferBase(target,0,buf);
gl.bufferData(target,count*32,gl.STREAM_READ);
gl.enable(gl.RASTERIZER_DISCARD);
let result='';
for(const [sign,eye] of [[1,-.032],[1,.032],[-1,7.5]]){
  gl.uniform2f(gl.getUniformLocation(program,'camera'),sign,eye);
  gl.beginTransformFeedback(gl.POINTS);
  gl.drawArrays(gl.POINTS,0,count);
  gl.endTransformFeedback();
  const data=new Uint8Array(count*32);
  gl.getBufferSubData(target,0,data);
  if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL2 feedback failed');
  let s='';
  for(let i=0;i<data.length;i+=32768)s+=String.fromCharCode(...data.subarray(i,i+32768));
  if(result && result!==s)throw Error('View-dependent motion, alpha or dither');
  result=s;
}
return [info,btoa(result)];
}"""


def smooth(lo, hi, x):
    v = np.clip((x-lo)/(hi-lo), 0., 1.)
    return v*v*(3.-2.*v)


def reference(a, t, v):
    """Double-precision articulated pose using a rotation matrix and route metadata."""
    h = a['travel'] + a['pause']
    back, u = divmod((t+a['phase']) % (2*h), h)
    f = min(1., u/a['travel'])
    root = np.array(a['start']) + np.subtract(a['end'], a['start'])*(1-f if back else f)
    yaw = a['heading'] + (np.pi*(back+smooth(a['travel'], h, u)) if a['steps'] else 0.)
    step = .325*np.sin(2*np.pi*a['steps']*f)
    x,y,z = v[:3]
    pivot, gain = v[-2:]
    dy = complex(y,z-pivot)*np.exp(1j*step*gain)
    xy = complex(dy.real,-x)*np.exp(1j*yaw)
    dz = dy.imag+pivot-.8*(1.-np.cos(max(0.,abs(step)-.145)))
    dz += .004*np.sin(2.6*t+a['phase'])*smooth(.8,1.6,dz)
    return root, root + [xy.real, xy.imag, dz]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium', default=shutil.which('chromium'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    paths = ['art/district7.bin','art/district7.json','preview/pose7.js',
             'preview/crowd7.js','Unity/Assets/Winter7/Shaders/Crowd.shader']
    files = [(ROOT/p).read_bytes() for p in paths]
    raw, meta, js, web, unity = files
    motion = js.decode().split('`')[1]
    block = unity.decode().split('// BEGIN SHARED')[1].split('// END SHARED')[0]
    assert motion == re.sub(r'float([234])',r'vec\1',textwrap.dedent(block)).replace('frac(','fract(')
    assert b'visibility(root,feet,dye.w,density)' in web
    assert b'visibility(root,_LocalFeet.xzyw,v.dye.w,_Density)' in unity
    info = json.loads(meta)
    people = info['actors']
    assert len(people) == 95
    rows = np.concatenate([np.frombuffer(raw, '<f4', m['count']*24, m['offset']).reshape(-1,24)
                           for m in info['meshes'] if m['material']=='Crowd']).astype(float)
    inputs, expected, fades = [], [], []
    ramp = np.array([0,.5,1,1.06,1.1,1.2,1.4,1.6,1.71,1.9,2,2.2,2.35,2.36,2.5,3])
    for a in people:
        body = rows[rows[:,9] == float(np.float32(a['rank']))]
        pts = [body[body[:,2].argmax()],body[body[:,2].argmin()]]
        for sign in (-1,1):
            arm = body[(body[:,23]*sign>0)&(np.abs(body[:,23])<1)]
            pts.append(arm[np.argmin(np.abs(arm[:,2]-arm[:,22]*.56))])
        def add(t, v, axis=0, d=4., density=1.):
            r, p = reference(a,t,v)
            foot = r.copy()
            foot[axis] += d
            inputs.append([*v[:3],*v[-2:],*v[10:22],*foot,1.,t,v[9],density])
            alpha = smooth(1.06,2.36,abs(d))*(1.-smooth(48,65,abs(d)))
            expected.append([*r,alpha if a['rank'] < density else 0.,*p])
        travel, pause = a['travel'], a['pause']
        h = travel + pause
        for t in [0.,*(2*h-a['phase']+leg+dt for leg in (0.,h)
                       for dt in (0.,.337*travel,.5*travel,travel,travel+.5*pause))]:
            for v in pts:
                add(t,v)
        for sign in (-1,1):
            fades.append(len(inputs))
            for d in np.r_[ramp[::-1],ramp]:
                add(0,pts[0],0,d*sign)
            for z in (.9,1.71,3,8,48,52,61,65,70):
                add(0,pts[0],2,z*sign)
        for density in (0.,.5,1.):
            add(0,pts[0],density=density)
    data = base64.b64encode(np.asarray(inputs,dtype='<f4').tobytes()).decode()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium,args=[
            '--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
        renderer, encoded = browser.new_page().evaluate(RUN,[motion,data])
        browser.close()
    got = np.frombuffer(base64.b64decode(encoded),'<f4').reshape(-1,8)
    error = got[:,:7] - expected
    worst = [np.linalg.norm(error[:,j:j+3],axis=1).max() for j in (0,4)]
    alpha = np.abs(error[:,3]).max()
    assert worst[0]<.0001 and worst[1]<.001 and alpha<.0001, (worst,alpha)
    assert np.all((got[:,7]>0)&(got[:,7]<1))
    for i in fades:
        near, away = got[i:i+2*len(ramp),3].reshape(2,-1)
        assert (np.diff(near)<=0).all() and (np.diff(away)>=0).all()
        assert np.array_equal(near[::-1],away) and near[0]==1 and near[-1]==0
    report = dict(renderer=renderer, routes=len(people), moving=sum(a['steps']>0 for a in people),
        casesPerView=len(inputs),samples='head, foot and both hands at t=0 and five phases per leg',
        maxRootErrorM=worst[0], maxVertexErrorM=worst[1], maxAlphaError=alpha,
        reversibleFadeSweeps=len(fades), proximityMeters=ramp.tolist(),
        verticalOffsetsBothSigns=[.9,1.71,3,8,48,52,61,65,70],density=[0,.5,1],
        views='Identical feedback with ±32 mm eye offsets and mirrored X. Synthetic transforms only.',
        hashes={p:hashlib.sha256(f).hexdigest() for p,f in zip(paths,files)})
    print(json.dumps(report,indent=2))
    if args.output:
        args.output.write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
