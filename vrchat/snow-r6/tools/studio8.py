"""Create the r8 replacement surfaces as a separate, editable Blender studio.

From the project root, using Blender 4.3.2 with its bundled NumPy

blender -b --factory-startup --python-exit-code 1 -P tools/studio8.py -- Frontage8.blend --report studio8.json
blender -b --factory-startup --python-exit-code 1 -P tools/studio8.py -- Frontage8.blend --verify

Build paths must be new. The project contains replacements only. Do not append
it over an untrimmed base scene. This script never opens or edits the base.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / 'art/front8.json'
GEOMETRY = ROOT / 'art/front8.bin'
ATLAS = {'front': ROOT / 'Unity/Assets/Winter8/Textures/Front.png',
         'print': ROOT / 'Unity/Assets/City/Textures/Print.png'}
LAYER = 'R8 • Replacement surfaces only'
README = 'R8 • はじめに / Read me'
WARNING = '単独編集用。元の街に重ねると立面が二重になります。 / Standalone editing layer. Do not overlay on the untrimmed city.'
GUIDE = """雪降る秋葉原   /   r8   店先と上階の編集室

""" + WARNING + """

収録範囲は差し替え用の立面、店頭展示、歩道際の仕上げです。
奥の建物、既存の入店できる売り場、道路や駅の全景は含みません。
旧街区の該当面は art/front8.json の cuts で指定されます。
このファイルでは旧街区を読み込まず、差し替え処理も行いません。

地区を展開し、B（建物）と E（外周辺）の番号から立面を選べます。
Pivot で立面を、G01 などの子で路面の展示一式を動かせます。
Upper は上部、Shared は複数の間口にまたがる部分、Through は上下をつなぐ部分です。
区分の境は高さ5 m。面がつながる部品は分割せず、一つに保ちます。
各棟の区間に属さない部分は別のコレクションに集めています。
Aprons は歩道際の仕上げ、Other intervals には既存の金具に付く交換用の印刷面が含まれます。
金具は元の街にあるため、一部の印刷面はこのファイルでは浮いて見えます。
看板や商品はマテリアルプレビュー、模型は編集モードのリンク選択で確認できます。
ピボットとカメラはアウトライナーから選択できます。表示にはオーバーレイで「エクストラ」を有効にします。
印刷画像2枚をファイルに内蔵。作業用の視点と照明は実機の見え方とは異なります。
変更はワールドに自動反映されません。再生成には tools/district8.py と tools/studio8.py を使用します。

Geometry from art/front8.bin only, in metres, +X east, +Y north, +Z up.
Source spans assign corners to elevations. Local X follows the edge, local Y enters the building.
Within a stream, components sharing vertices stay together. Ground units are assigned
only when fully inside one recorded interval. Other parts keep their shared parent.
G numbers are local display indices. Higher walls are grouped by elevation, not inferred tenants.
Aprons and other intervals have separate collections. The folded inserts can be
selected individually. Their existing mounts are part of the base city.
On each mesh, SourceFace is the original zero-based triangle number in source_stream.
UVMap is per corner. Pigment is linear RGB converted from sRGB. Light stores the raw emission gain.
Front.png and Print.png are packed as sRGB. The halo planes are preserved but hidden as in the base studio.
No scripts run inside this file. The saved scene does not change Unity or browser assets.

地理データの加工と AI を使った造形・看板・配色。店名・商品・内装は創作です。
道路と歩道の位置を加工。© OpenStreetMap contributors
https://www.openstreetmap.org/copyright  ODbL 1.0   geo/osm/README.md
建物形状と高さを座標変換・簡略化し立面を制作。
3D都市モデル（Project PLATEAU）千代田区（2025年度）（東京都・国土交通省都市局）
https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025
https://creativecommons.org/licenses/by/4.0/   geo/plateau/README.md
詳細は配布資料の ATTRIBUTION.md、LICENSE.md、docs/PRINT-FONT.txt を参照してください。
"""


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def sha(content):
    return hashlib.sha256(content).hexdigest()


def linear(rgb):
    return np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055)**2.4)


def edge_id(edge):
    return f"B{edge['building']:03d}.E{edge['edge']:02d}"


def frame(edge):
    c, s = cos(edge['angle']), sin(edge['angle'])
    return np.array([*edge['center'], 0.]), np.array(((c, -s, 0.), (s, c, 0.), (0., 0., 1.)))


def islands(points):
    """Label the connected triangle sets within one declared edge and material."""
    _, inv = np.unique(points, axis=0, return_inverse=True)
    triangles = inv.reshape(-1, 3)
    parent = list(range(int(inv.max())+1))

    def root(v):
        while v != parent[v]:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for i, j, k in triangles.tolist():
        a = root(i)
        parent[root(j)] = a
        parent[root(k)] = a
    roots = np.array([root(i) for i in range(len(parent))], dtype=np.int32)
    return np.unique(roots[triangles[:, 0]], return_inverse=True)[1].ravel()


def sections(edge, xyz):
    """Conservative editing groups. Never snap, cut or duplicate geometry."""
    center, rotation = frame(edge)
    points = (xyz.astype(float)-center) @ rotation
    ids = islands(xyz)
    n = int(ids.max())+1
    lo, hi = np.full((n, 3), np.inf), np.full((n, 3), -np.inf)
    np.minimum.at(lo, np.repeat(ids, 3), points)
    np.maximum.at(hi, np.repeat(ids, 3), points)
    ground = [r for r in edge['rows'] if r['level'] == 'ground']
    # Allow only the rounding of the source ENU float32 and written schedule.
    eps = .00008
    groups = []
    for start, end in zip(lo, hi):
        if start[2] >= 5.-eps:
            groups.append('Upper')
        elif end[2] > 5.+eps:
            groups.append('Through')
        else:
            rows = [j for j, row in enumerate(ground)
                    if start[0] >= row['x']-row['width']/2-eps
                    and end[0] <= row['x']+row['width']/2+eps]
            groups.append(f'G{rows[0]+1:02d}' if len(rows)==1 else 'Shared')
    labels = np.asarray(groups)[ids]
    for label in sorted(set(groups)):
        yield label, np.flatnonzero(labels == label)


class Source:
    """Validate the complete stream table and account for all gaps between spans."""
    def __init__(self):
        paths = (LAYOUT, GEOMETRY, *ATLAS.values())
        files = {p:p.read_bytes() for p in paths}
        self.hashes = {p.name:sha(data) for p, data in files.items()}
        self.textures = {k:files[path] for k, path in ATLAS.items()}
        self.d = d = json.loads(files[LAYOUT])
        require(d['version']==8 and d['sha']==self.hashes[GEOMETRY.name], 'Mismatched r8 pair')
        self.edges = {edge_id(e):e for e in d['streets']}
        require(len(self.edges)==len(d['streets'])==d['stats']['faces'], 'Duplicate elevation')
        spans = defaultdict(list)
        for owner, edge in self.edges.items():
            for name, (i, j) in edge['spans'].items():
                require(0 <= i < j and i%3==j%3==0, f'Bad span {owner} {name}')
                spans[name].append((i,j,owner))
        self.parts = []
        self.streams = {}
        marker = 0
        for m in d['meshes']:
            name, mat, length = m['name'], m['material'], m['count']
            require(mat in {'glass','front','print','halo','snowbank','solid'}, mat)
            require(name not in self.streams and marker==m['offset'] and length>0
                    and length%3==0, f'Bad stream {name}')
            a = np.frombuffer(files[GEOMETRY], dtype='<f4', offset=marker,
                              count=length*12).reshape(-1,12)
            require(np.isfinite(a).all(), f'Invalid data in {name}')
            self.streams[name] = (mat, a)
            marker += length*48
            pos = 0
            for i, j, owner in sorted(spans.pop(name, [])):
                require(pos <= i and j <= length, f'Overlapping or invalid spans in {name}')
                if pos < i:
                    self.unassigned(name, pos, i)
                for label, triangle in sections(self.edges[owner], a[i:j,:3]):
                    self.parts.append((name,owner,label,triangle+i//3))
                pos = j
            if pos < length:
                self.unassigned(name, pos, length)
        require(not spans, 'Span references a missing stream')
        self.triangles = marker//144
        require(marker==len(files[GEOMETRY]) and self.triangles==d['stats']['added'], 'Size mismatch')

    def unassigned(self, name, i, j):
        category = 'Aprons' if name.startswith('Apron8') else 'Other intervals'
        mat, stream = self.streams[name]
        if mat == 'front':
            # Inserts on the original city fixtures are independent components.
            # Use the actual edge returns, never a fixed count or inferred shop.
            ids = islands(stream[i:j,:3])
            for idx in np.unique(ids):
                self.parts.append((name,None,category,np.flatnonzero(ids==idx)+i//3))
        else:
            self.parts.append((name,None,category,np.arange(i//3,j//3)))


def collection(parent, name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def object_in(group, name, data=None, parent=None):
    o = bpy.data.objects.new(name, data)
    group.objects.link(o)
    o.parent = parent
    if data is None:
        o.empty_display_type = 'PLAIN_AXES'
        o.empty_display_size = .24
    return o


def packed(k, data):
    name = ATLAS[k].name
    im = bpy.data.images.new(name, width=4096, height=4096)
    im.source = 'FILE'
    im.colorspace_settings.name = 'sRGB'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.filepath_raw = '//'+name
    im.pack(data=data, data_len=len(data))
    im.use_fake_user = True
    return im


def material(k, images):
    m = bpy.data.materials.new('R8 • '+k)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()

    def node(t, x, y):
        n = nodes.new(t)
        n.location = x,y
        return n

    out = node('ShaderNodeOutputMaterial',590,120)
    if k == 'halo':
        links.new(node('ShaderNodeBsdfTransparent',240,120).outputs[0], out.inputs['Surface'])
        return m
    bs = node('ShaderNodeBsdfPrincipled',195,120)
    links.new(bs.outputs[0], out.inputs['Surface'])
    bs.inputs['Roughness'].default_value = {'snowbank':.74,'glass':.16}.get(k,.42)
    bs.inputs['Metallic'].default_value = .68 if k=='glass' else .13
    if k == 'glass':
        bs.inputs['Alpha'].default_value = .109
        m.surface_render_method = 'BLENDED'
    paint = node('ShaderNodeAttribute',-920,60)
    paint.attribute_name = 'Pigment'
    color = paint.outputs['Color']
    if k in images:
        tex = node('ShaderNodeTexImage',-920,460)
        tex.image = images[k]
        tex.label = 'sRGB • packed'
        mul = node('ShaderNodeMixRGB',-410,340)
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.
        links.new(tex.outputs['Color'],mul.inputs[1])
        links.new(color,mul.inputs[2])
        color = mul.outputs[0]
        nodes.active = tex
    light = node('ShaderNodeAttribute',-920,-225)
    light.attribute_name = 'Light'
    gain = node('ShaderNodeMath',-410,-185)
    gain.operation = 'MULTIPLY'
    gain.label = 'Studio exposure'
    gain.inputs[1].default_value = 1.55 if k in images else 1.36
    links.new(light.outputs['Fac'],gain.inputs[0])
    for port in ('Base Color','Emission Color'):
        links.new(color,bs.inputs[port])
    links.new(gain.outputs[0],bs.inputs['Emission Strength'])
    return m


def write(seq, field, a, dtype=np.float32):
    seq.foreach_set(field, np.ascontiguousarray(a,dtype=dtype).ravel())


def create_mesh(name, points, a, triangle, material):
    xyz, idx = np.unique(points.astype(np.float32), axis=0, return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(xyz))
    write(me.vertices,'co',xyz)
    me.loops.add(len(a))
    write(me.loops,'vertex_index',idx,np.int32)
    me.polygons.add(len(triangle))
    write(me.polygons,'loop_start',np.arange(0,len(a),3),np.int32)
    me.update()
    write(me.uv_layers.new(name='UVMap').data,'uv',a[:,6:8])
    paint = np.column_stack((linear(a[:,8:11]),np.ones(len(a),dtype='f')))
    write(me.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='CORNER').data,
          'color',paint)
    write(me.attributes.new('Light','FLOAT','CORNER').data,'value',a[:,11])
    write(me.attributes.new('SourceFace','INT','FACE').data,'value',triangle,np.int32)
    me.materials.append(material)
    return me


def stage(sc, source):
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.
    sc['R8'] = WARNING
    sc['source_sha256'] = source.d['sha']
    sc['reference_base_sha256'] = source.d['base']
    sc.world = bpy.data.worlds.new('Evening • studio')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.112,.156,.235,1.)
    bg.inputs['Strength'].default_value = .86
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = 4.
    sc.render.filepath = '//renders/'
    sc.render.resolution_x, sc.render.resolution_y = 1600,900
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    bpy.data.texts.new(README).write(GUIDE)
    layer = collection(sc.collection,LAYER)
    layer['warning'] = WARNING
    ctrl = {}
    districts = {}
    for key,e in source.edges.items():
        area = e['district']
        if area not in districts:
            districts[area] = collection(layer,'R8 • '+area.title())
        group = collection(districts[area],key+' • '+e['style'])
        o = object_in(group,'Pivot • '+key)
        o.location = (*e['center'],0.)
        o.rotation_euler.z = e['angle']
        o['schedule'] = json.dumps(e['rows'],ensure_ascii=False,separators=(',',':'))
        for attr in ('building','edge','district','style','height','width'):
            o[attr] = e[attr]
        ctrl[key] = group,o
    return layer,ctrl


def install_geometry(source,layer,ctrl):
    images = {k:packed(k,a) for k,a in source.textures.items()}
    mats = {k:material(k, images) for k in sorted({a[0] for a in source.streams.values()})}
    bays, extra = {}, {}
    for stream, owner, part, tri in source.parts:
        k,values = source.streams[stream]
        a = values.reshape(-1,3,12)[tri].reshape(-1,12)
        pos = a[:,:3].astype(float)
        if owner is None:
            if part not in extra:
                extra[part] = collection(layer,'R8 • '+part)
            group,parent = extra[part],None
            name = stream+f' • {tri[0]}'
        else:
            group,parent = ctrl[owner]
            edge = source.edges[owner]
            pivot, rotation = frame(edge)
            pos = (pos-pivot) @ rotation
            if part.startswith('G'):
                rows = [r for r in edge['rows'] if r['level']=='ground']
                row = rows[int(part[1:])-1]
                if (owner,part) not in bays:
                    label = row['use'] if row['status']=='display' else row['status']
                    bay = object_in(group,owner+' • '+part+' • '+str(label),parent=parent)
                    bay.location.x = row['x']
                    bay['bay'] = part
                    bay['status'] = row['status']
                    bay['width_m'] = row['width']
                    if row['use']:
                        bay['use'] = row['use']
                    bays[owner,part] = bay
                parent = bays[owner,part]
                pos[:,0] -= row['x']
            name = owner+' • '+part+' • '+k
        center = (pos.min(axis=0)+pos.max(axis=0))*.5
        me = create_mesh(name,pos-center,a,tri,mats[k])
        obj = object_in(group,name,me,parent)
        obj.location = center
        obj['source_stream'] = stream
        obj['section'] = part
        obj['elevation'] = owner or ''
        if k=='halo':
            obj.hide_render = True
            obj.hide_set(True)
        if k=='glass':
            obj.visible_shadow = False


def viewpoints(sc, source):
    # Deliberately outside the mesh collection. These are inspection viewpoints,
    # not claims about which positions are walkable in the full world.
    rig = collection(sc.collection,'R8 • Studio cameras')
    focus = None
    views = [('B098.E01',-9.5,3.5,8.4,2.75),('B113.E02',1.,2.9,7.9,3.05),
             ('B093.E07',0.,1.28,8.3,2.64),('B156.E02',0.,1.28,6.6,2.64),
             ('B046.E01',0.,1.28,6.5,2.64)]
    for key,x,side,d,z in views:
        if key not in source.edges:
            continue
        pivot, rotation = frame(source.edges[key])
        cam = object_in(rig,'Study • '+key,bpy.data.cameras.new(key))
        cam.data.lens = 25
        cam.location = pivot + rotation @ np.array((x+side,-d,1.60))
        target = Vector(pivot + rotation @ np.array((x,.12,z)))
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        if not focus:
            focus = target
            sc.camera = cam
    if focus is None:
        return
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = focus
            view.region_3d.view_rotation = sc.camera.rotation_euler.to_quaternion()
            view.region_3d.view_distance = (focus-sc.camera.location).length
            view.region_3d.view_perspective = 'PERSP'
            view.lens = 35
            view.shading.color_type = 'VERTEX'
            view.shading.use_scene_world = True
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = True
            view.overlay.show_extras = False
            view.overlay.show_relationship_lines = False
            view.overlay.show_floor = False
            view.overlay.show_axis_x = view.overlay.show_axis_y = False


def build(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    layer,ctrl = stage(sc,source)
    install_geometry(source,layer,ctrl)
    viewpoints(sc,source)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=False)


def read(seq, field, n=1, dtype=np.float32):
    a = np.empty((len(seq),n),dtype)
    seq.foreach_get(field,a.ravel())
    return a if n>1 else a.ravel()


def verify(source, path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    require(sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1., 'Scale changed')
    require(sc.get('R8')==WARNING and bpy.data.texts[README].as_string()==GUIDE, 'Missing layer guide')
    require(not bpy.data.libraries and sc.get('source_sha256')==source.d['sha'], 'Wrong blend or linked data')
    require(not bpy.utils.blend_paths() and not any(t.use_module for t in bpy.data.texts),
            'External path or embedded script')
    cameras = [o for o in sc.objects if o.type=='CAMERA']
    require(sc.camera in cameras and all(abs(cam.location.z-1.6)<.00001 for cam in cameras),
            'Missing camera or wrong eye height')
    layer = sc.collection.children[LAYER]
    require(layer.get('warning')==WARNING, 'Missing standalone warning')
    packed_files = {}
    for k, atlas in ATLAS.items():
        im = bpy.data.images[atlas.name]
        require(im.packed_file and im.filepath==im.packed_files[0].filepath=='//'+atlas.name,
                f'Unpacked or external image {im.name}')
        require(tuple(im.size)==(4096,4096) and im.has_data, f'Bad image {im.name}')
        require(im.alpha_mode=='CHANNEL_PACKED' and im.colorspace_settings.name=='sRGB', im.name)
        require(im.packed_file.data==source.textures[k], f'Changed atlas {im.name}')
        packed_files[im.name] = dict(sha256=sha(im.packed_file.data),size=list(im.size))
    materials = {mat:'R8 • '+mat for mat, _ in source.streams.values()}
    for k,name in materials.items():
        nodes = bpy.data.materials[name].node_tree.nodes
        images = [n.image.name for n in nodes if n.type=='TEX_IMAGE']
        require(images==([ATLAS[k].name] if k in ATLAS else []), name)
        if k!='halo':
            attrs = {n.attribute_name for n in nodes if n.type=='ATTRIBUTE'}
            require(attrs=={'Pigment','Light'}, f'Missing corner attributes {name}')
    errors = {}

    def check(name, delta, limit):
        errors[name] = max(errors.get(name,0.),float(np.abs(delta).max()))
        require(np.isfinite(delta).all() and errors[name] <= limit, f'{name} error {errors[name]}')

    expected = {(k,owner or '',section,int(ids[0])):ids for k,owner,section,ids in source.parts}
    require(len(expected)==len(source.parts),'Duplicate part key')
    seen = {k:np.zeros(len(a)//3,dtype=np.int32) for k,(_,a) in source.streams.items()}
    by_material, by_section = Counter(),Counter()
    mesh_count, vertices = 0,0
    for o in sc.objects:
        if o.type!='MESH':
            continue
        require(o.name in layer.all_objects and not o.modifiers, f'Unexpected mesh {o.name}')
        name,owner,section = o['source_stream'],o['elevation'],o['section']
        mat,a = source.streams[name]
        me = o.data
        require(len(me.materials)==1 and me.materials[0].name==materials[mat], o.name)
        require(o.hide_render==(mat=='halo'), f'Incorrect render flag {o.name}')
        require(me.attributes['SourceFace'].domain=='FACE',o.name)
        ids = read(me.attributes['SourceFace'].data,'value',dtype=np.int32)
        require(np.array_equal(ids,expected.pop((name,owner,section,int(ids[0])))), o.name)
        if owner:
            pivot = o.parent
            if section.startswith('G'):
                require(pivot['bay']==section, o.name)
                pivot = pivot.parent
            require(pivot.name=='Pivot • '+owner and pivot.parent is None, o.name)
        np.add.at(seen[name],ids,1)
        ref = a.reshape(-1,3,12)[ids].reshape(-1,12)
        idx = read(me.loops,'vertex_index',dtype=np.int32)
        require(len(idx)==len(ref) and len(me.polygons)*3==len(idx), f'Bad topology {o.name}')
        tr = np.array(o.matrix_world,dtype=float)
        xyz = read(me.vertices,'co',3)[idx] @ tr[:3,:3].T + tr[:3,3]
        check('xyz_m',xyz-ref[:,:3],.00005)
        check('uv',read(me.uv_layers['UVMap'].data,'uv',2)-ref[:,6:8],0.)
        check('linear_rgb',read(me.color_attributes['Pigment'].data,'color',4)[:,:3]-linear(ref[:,8:11]),.000001)
        check('emission',read(me.attributes['Light'].data,'value')-ref[:,11],0.)
        corner = xyz.reshape(-1,3,3)
        cross = np.cross(corner[:,1]-corner[:,0],corner[:,2]-corner[:,0])
        norm = np.linalg.norm(cross,axis=1)
        require((norm>0.).all(), f'Degenerate faces {o.name}')
        direction = np.sum(cross*ref[::3,3:6],axis=1)/norm
        check('winding_1_minus_cos',1.-direction,.001)
        by_material[mat] += len(ids)
        by_section['Ground bays' if section.startswith('G') else section] += len(ids)
        mesh_count += 1
        vertices += len(me.vertices)
    require(not expected and all(np.all(x==1) for x in seen.values()), 'Missing or duplicate source faces')
    require(sum(by_material.values())==source.triangles and mesh_count==len(bpy.data.meshes), 'Unexpected geometry')
    require({o.name for o in sc.objects if o.name.startswith('Pivot • ')}==
            {'Pivot • '+name for name in source.edges},'Missing elevation controls')
    return dict(passed=True,blender=bpy.app.version_string,scope='standalone replacements only',
                world_units='m',input_sha256=source.hashes,base_sha256=source.d['base'],
                source_streams=len(source.streams),elevations=len(source.edges),
                ground_controls=sum('bay' in o for o in sc.objects),
                print_inserts=sum(o.get('section')=='Other intervals' and
                                  o['source_stream'].endswith('_front') for o in sc.objects),
                cameras=len(cameras),camera_z_m=1.6,external_files=bpy.utils.blend_paths(),meshes=mesh_count,
                vertices=vertices,corners=source.triangles*3,triangles=source.triangles,
                triangles_by_material=dict(sorted(by_material.items())),
                triangles_by_section=dict(sorted(by_section.items())),
                coverage='Every source triangle exactly once',packed_sRGB=packed_files,
                max_abs_errors=errors,blend_bytes=path.stat().st_size,blend_sha256=sha(path.read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--verify',action='store_true',help='Only reopen and check an existing r8 studio')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    output = args.output.resolve()
    if output.suffix.lower()!='.blend' or args.output.is_symlink():
        parser.error('Provide a .blend file path')
    if args.verify:
        if not output.is_file():
            parser.error('Verification needs the existing r8 studio file')
    elif output.exists() or not output.parent.is_dir():
        parser.error('Use a new output name in an existing directory')
    if args.report and (args.report.suffix.lower()!='.json' or args.report.exists() or
                        not args.report.parent.is_dir() or args.report.is_symlink()):
        parser.error('Use a new .json report path')
    source = Source()
    if not args.verify:
        build(source,output)
    report = json.dumps(verify(source,output),indent=2,ensure_ascii=False)
    if args.report:
        with args.report.open('x',encoding='utf-8') as f:
            f.write(report+'\n')
    print(report)


if __name__=='__main__':
    main()
