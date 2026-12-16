"""Standalone additive r7 layer. No full city dependency in the saved file.

blender -b --factory-startup --python-exit-code 1 -P tools/studio7.py -- Street7.blend --report studio7.json

Supply new output names on each run. Blender 4.3.2 includes NumPy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'art'
PRINT = ROOT / 'Unity/Assets/City/Textures/Print.png'
STAMP = 18.
LAYER = 'R7 • Street'
HELP = """雪降る秋葉原   /   r7   冬の街路
このファイルは追加レイヤーのみです。元街区と同じ座標系、原点、メートル単位です。
既存の街に追加するには、街の作業コピーで「アペンド」から Collection > R7 • Street を選択。
独立した人物メッシュ、非描画の経路、看板と店頭装飾を編集できます。
18 秒時点の静止ポーズです。歩行・方向転換・近接フェードは Unity とブラウザ側で動作します。
人物の関節高と回転係数は Hip と Swing、静止時の形は Rest に保存しました。
印刷アトラスは同梱済みです。確認にはマテリアルプレビューを使ってください。
経路の変更は tools/flows.py、衣服は tools/winter_people.py、街の装飾は tools/shop_scene.py から再生成します。
編集内容は自動的にはワールドへ戻りません。出典とライセンスは配布資料を参照してください。

ENU metres. +X east, +Y north, +Z up. Append Collection > R7 • Street, without translation.
Frozen at 18 s, frame 433 at 24 fps, full density. Live motion and proximity fade are in Unity and WebGL only.
Route curves are non-rendering controls for inspection. A stationary shopper has coincident endpoints.
Per-corner Pigment is linear RGB. Light stores emission gain. UVMap uses the original packed sRGB atlas.
The shader here is for editing. Match material names to Winter • solid and Winter • print in the base city.
"""


def smooth(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


def pose(v):
    """Decode the same 24-float ENU payload used by the runtime shaders."""
    s = v[0]
    travel, pause, phase, steps = s[17:21]
    h = travel + pause
    t = (STAMP + phase) % (2*h)
    back = int(t >= h)
    u = t - back*h
    f = min(1., u/travel)
    origin = s[10:13] + s[14:17]*(1.-f if back else f)
    yaw = s[13] + (np.pi*(back + smooth((u-travel)/pause)) if steps else 0.)
    stride = .325*np.sin(2*np.pi*steps*f)
    x, y, z = v[:,:3].T
    hip, gain = v[:,22:24].T
    c, sn = np.cos(stride*gain), np.sin(stride*gain)
    forward = y*c - (z-hip)*sn
    up = y*sn + (z-hip)*c + hip
    up -= .80*(1.-np.cos(max(0.,abs(stride)-.145)))
    up += .004*np.sin(2.6*STAMP+phase)*smooth((up-.8)/.8)
    return origin, np.column_stack((np.cos(yaw)*forward + np.sin(yaw)*x,
                                    np.sin(yaw)*forward - np.cos(yaw)*x, up))


def material(k, image):
    m = bpy.data.materials.new('Winter • '+k)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bs = nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = .42
    bs.inputs['Metallic'].default_value = .17
    def attribute(name,y):
        a = nodes.new('ShaderNodeAttribute')
        a.attribute_name = name
        a.location = -900,y
        return a.outputs
    color = attribute('Pigment',180)[0]
    if k == 'print':
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = image
        tex.location = -900,510
        mul = nodes.new('ShaderNodeMixRGB')
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.
        mul.location = -560,330
        links.new(color,mul.inputs[1])
        links.new(tex.outputs[0],mul.inputs[2])
        color = mul.outputs[0]
    gain = nodes.new('ShaderNodeMath')
    gain.operation = 'MULTIPLY'
    gain.inputs[1].default_value = 1.55 if k=='print' else 1.36
    gain.location = -510,-120
    links.new(attribute('Light',-120)['Fac'],gain.inputs[0])
    links.new(gain.outputs[0],bs.inputs['Emission Strength'])
    for socket in ('Emission Color','Base Color'):
        links.new(color,bs.inputs[socket])
    return m


def linear(rgb):
    return np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)


def add(collection, name, data):
    obj = bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    return obj


def curve(collection, a):
    name = 'Route • '+a['name']
    cu = bpy.data.curves.new(name,'CURVE')
    cu.dimensions = '3D'
    path = cu.splines.new('POLY')
    path.points.add(1)
    for p,k in zip(path.points, ('start','end')):
        p.co = (*a[k],1.)
    obj = add(collection,name,cu)
    obj.hide_render = True
    obj['actor'] = a['name']
    obj['stationary'] = not bool(a['steps'])


def attributes(a, actor):
    if actor:
        color = linear(a[:,6:9])
        props = {'Light':np.full(len(a),.21), 'Rest':a[:,:3],
                 'Hip':a[:,22], 'Swing':a[:,23]}
    else:
        color = linear(a[:,8:11])
        props = {'Light':a[:,11], 'UVMap':a[:,6:8]}
    props['Pigment'] = np.column_stack((color,np.ones(len(a))))
    return props


def mesh(collection, name, points, origin, props, mat):
    xyz, ix = np.unique(points,axis=0,return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata(xyz.tolist(),[],ix.reshape(-1,3).tolist())
    me.update()
    for key,v in props.items():
        if key=='UVMap':
            data = me.uv_layers.new(name=key).data
            field = 'uv'
        elif key=='Pigment':
            data = me.color_attributes.new(name=key,type='FLOAT_COLOR',domain='CORNER').data
            field = 'color'
        else:
            kind,field = ('FLOAT','value') if v.ndim==1 else ('FLOAT_VECTOR','vector')
            data = me.attributes.new(key,kind,'CORNER').data
        data.foreach_set(field,np.ascontiguousarray(v,dtype=np.float32).ravel())
    me.materials.append(mat)
    obj = add(collection,name,me)
    obj.location = origin.tolist()
    return obj


def streams(d):
    raw = np.memmap(ART/'district7.bin',dtype='<f4',mode='r')
    for m in d['meshes']:
        i = m['offset']//4
        v = raw[i:i+m['count']*m['stride']].reshape(-1,m['stride']).astype(float)
        if m['material']=='Crowd':
            n = 0
            for j in m['actors']:
                a = d['actors'][j]
                sub = v[v[:,9]==float(np.float32(a['rank']))]
                assert len(sub) > 0 and len(sub)%3==0
                n += len(sub)
                origin, points = pose(sub)
                yield a['name'], origin, points, attributes(sub,True), 'solid', a
            assert n == len(v)
        else:
            origin = .5*(v[:,:3].min(axis=0)+v[:,:3].max(axis=0))
            yield m['name'], origin, v[:,:3]-origin, attributes(v,False), m['material'], None


def build(d):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1
    sc.render.filepath = '//renders/'
    sc.render.fps = 24
    sc.frame_end = 1440
    sc.frame_set(433)
    sc['r7'] = HELP
    sc.world = bpy.data.worlds.new('Winter • Studio')
    sc.world.color = (.09,.13,.21)
    bpy.data.texts.new('R7 • Read me').write(HELP)
    def group(name,parent):
        c = bpy.data.collections.new(name)
        parent.children.link(c)
        return c
    base = group(LAYER,sc.collection)
    market = group('R7 • Market',base)
    actors = {k:group('R7 • '+k,base) for k in d['stats']['zones']}
    paths = group('R7 • Guides',base)
    paths.hide_render = True
    image = bpy.data.images.new('Print.png',width=4096,height=4096)
    image.source = 'FILE'
    image.colorspace_settings.name = 'sRGB'
    image.alpha_mode = 'CHANNEL_PACKED'
    image.filepath_raw = '//Print.png'
    source = PRINT.read_bytes()
    assert len(source) <= 10*1024**2
    image.pack(data=source,data_len=len(source))
    mats = {k:material(k,image) for k in ('solid','print')}
    for name,origin,p,props,k,a in streams(d):
        o = mesh(actors[a['zone']] if a else market,name,p,origin,props,mats[k])
        if a:
            for key,value in a.items():
                o[key] = value
            curve(paths,a)
        else:
            o['source_stream'] = name
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (104,-5,2.7)
            view.region_3d.view_distance = 24
            view.shading.color_type = 'VERTEX'
            view.overlay.show_floor = False
            view.overlay.show_axis_x = view.overlay.show_axis_y = False


def read(seq,name,n,dtype=np.float32):
    buf = np.empty((len(seq),n),dtype=dtype)
    seq.foreach_get(name,buf.ravel())
    return buf


def verify(d, output):
    bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False)
    assert not bpy.data.libraries
    sc = bpy.context.scene
    assert sc.frame_current==433 and sc.unit_settings.scale_length==1
    image = bpy.data.images['Print.png']
    assert image.filepath=='//Print.png' and image.colorspace_settings.name=='sRGB'
    assert bytes(image.packed_file.data)==PRINT.read_bytes()
    assert image.packed_files[0].filepath=='//Print.png'
    assert tuple(image.size)==(4096,4096) and image.has_data
    errors = {}
    def check(k,delta):
        errors[k] = max(errors.get(k,0.), float(np.abs(delta).max()))
        assert errors[k] < (.00005 if k.endswith('_m') else .00001), (k,errors[k])
    triangles = 0
    for name,origin,p,props,k,a in streams(d):
        o = sc.objects[name]
        me = o.data
        assert me.materials[0].name=='Winter • '+k
        idx = read(me.loops,'vertex_index',1,np.int32).ravel()
        assert len(idx)==len(p)
        triangles += len(me.polygons)
        check('xyz_m',read(me.vertices,'co',3)[idx].astype(float)+np.array(o.location)-origin-p)
        for key,values in props.items():
            if key=='UVMap':
                actual = read(me.uv_layers[key].data,'uv',2)
            elif key=='Pigment':
                actual = read(me.color_attributes[key].data,'color',4)
            else:
                actual = read(me.attributes[key].data,'value',1).ravel() if values.ndim==1 else read(me.attributes[key].data,'vector',3)
            check(key,actual-values)
        if a:
            c = sc.objects['Route • '+name]
            assert c.hide_render
            check('route_m',np.array([p.co[:3] for p in c.data.splines[0].points])-[a['start'],a['end']])
    assert len(bpy.data.curves)==len(d['actors'])
    assert triangles==sum(m['triangles'] for m in d['meshes'])
    return dict(blender=bpy.app.version_string,actors=len(d['actors']),guides=len(bpy.data.curves),
                input_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                              for f in (ART/'district7.bin',ART/'district7.json')},
                meshes=len(bpy.data.meshes),triangles=triangles,static_pose_s=STAMP,max_error=errors,
                print_sha256=hashlib.sha256(image.packed_file.data).hexdigest(),
                blend_sha256=hashlib.sha256(output.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--report',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    output = args.output.resolve()
    if output.suffix!='.blend' or output.exists() or args.output.is_symlink():
        parser.error('Provide a new .blend path')
    if args.report and (args.report.suffix!='.json' or args.report.exists() or args.report.is_symlink()):
        parser.error('Provide a new .json path')
    d = json.loads((ART/'district7.json').read_bytes())
    build(d)
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=False)
    report = json.dumps(verify(d,output),indent=2)
    print(report)
    if args.report:
        with args.report.open('x',encoding='utf-8') as f:
            f.write(report+'\n')


if __name__=='__main__':
    main()
