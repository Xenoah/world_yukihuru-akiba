"""Rebuild the editable scene, including light rigs, guides, switches, and three-car master."""
import bpy,numpy as np,sys,math,json,random
from mathutils import Vector
from pathlib import Path
from math import *
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import city_actions
ART=ROOT/'art';TEX=ROOT/'Unity/Assets/City/Textures'
D=json.loads((ART/'city.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.use_denoising=False
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.render.fps=24;sc.frame_end=1440
sc.cycles.max_bounces=5;sc.cycles.glossy_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.transparent_max_bounces=6
sc.cycles.sample_clamp_indirect=5
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Blue hour');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.085,.144,.29,1);bg.inputs[1].default_value=.48
sc.world.mist_settings.start=12;sc.world.mist_settings.depth=286;sc.world.mist_settings.falloff='LINEAR'
sc.view_layers[0].use_pass_mist=True
sc.use_nodes=True
nt=sc.node_tree;nt.nodes.clear()
layers=nt.nodes.new('CompositorNodeRLayers');layers.location=(-550,130)
mist=nt.nodes.new('CompositorNodeMixRGB');mist.location=(-340,110);mist.inputs[2].default_value=(.033,.058,.125,1)
volume=nt.nodes.new('CompositorNodeMath');volume.location=(-552,-220);volume.operation='POWER';volume.inputs[1].default_value=.87
depth=nt.nodes.new('CompositorNodeMath');depth.location=(-323,-220);depth.operation='MULTIPLY';depth.inputs[1].default_value=.79
nt.links.new(layers.outputs['Mist'],volume.inputs[0]);nt.links.new(volume.outputs[0],depth.inputs[0]);nt.links.new(depth.outputs[0],mist.inputs[0])
nt.links.new(layers.outputs['Image'],mist.inputs[1])
gl=nt.nodes.new('CompositorNodeGlare');gl.location=(-110,110);gl.glare_type='FOG_GLOW';gl.quality='HIGH';gl.threshold=1.08;gl.size=7;gl.mix=-.56
nt.links.new(mist.outputs[0],gl.inputs[0]);output=nt.nodes.new('CompositorNodeComposite');output.location=(110,110);nt.links.new(gl.outputs[0],output.inputs[0])
def collect(s):
 ob=bpy.data.collections.new(s);sc.collection.children.link(ob);return ob
C={k:collect(k) for k in ['01  Station • gate and map','02  Building sectors','03  Shop interiors','04  Viaduct and train','05  Furniture and power','06  Asphalt and footways','07  Vehicles and figures','08  Light pools','09  Viewpoints','10  Survey guides','11  Flurries','12  Extras','13  Platform • stair and canopy']}
def link(o,k):list(C.values())[k-1].objects.link(o);return o
def empty(s,k,x):
 ob=bpy.data.objects.new(s,None);ob.location=x;ob.empty_display_size=.32;return link(ob,k)
imgs={}
for t,file in [('print','Print'),('board','Guide'),('asphalt','Asphalt')]:
 im=bpy.data.images.load(str(TEX/(file+'.png')));im.alpha_mode='CHANNEL_PACKED';im.pack();im.filepath='//../Unity/Assets/City/Textures/'+file+'.png';imgs[t]=im
def shader(k):
 m=bpy.data.materials.new('Winter • '+k);m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links
 def node(t,x,y):
  o=n.new(t);o.location=(x,y);return o
 def mul(one,two,x,y):
  a=node('ShaderNodeMixRGB',x,y);a.blend_type='MULTIPLY';a.inputs[0].default_value=1;L.new(one,a.inputs[1]);L.new(two,a.inputs[2]);return a.outputs[0]
 n.clear();out=node('ShaderNodeOutputMaterial',660,50)
 bs=node('ShaderNodeBsdfPrincipled',365,50);L.new(bs.outputs[0],out.inputs[0])
 shade=node('ShaderNodeAttribute',-790,240);shade.attribute_name='Pigment'
 energy=node('ShaderNodeAttribute',-790,-125);energy.attribute_name='Light'
 c=shade.outputs[0]
 if k in imgs:
  tx=node('ShaderNodeTexImage',-785,595);tx.image=imgs[k]
  c=mul(c,tx.outputs[0],-385,460)
 if k in ['solid','snowbank']:
  # World-space marks and micro-pitting, enough variation for close-ups.
  geom=node('ShaderNodeNewGeometry',-1090,630);grain=node('ShaderNodeTexNoise',-815,811);grain.inputs['Scale'].default_value=7.4;grain.inputs['Detail'].default_value=4.9;grain.inputs['Roughness'].default_value=.64
  L.new(geom.outputs['Position'],grain.inputs[0])
  wear=node('ShaderNodeMapRange',-539,859);wear.inputs[3].default_value=.49;wear.inputs[4].default_value=1.46;L.new(grain.outputs[0],wear.inputs[0])
  c=mul(c,wear.outputs[0],-196,667)
  bump=node('ShaderNodeBump',52,829);bump.inputs['Distance'].default_value=.004;bump.inputs['Strength'].default_value=.29
  L.new(grain.outputs[0],bump.inputs['Height']);L.new(bump.outputs[0],bs.inputs['Normal'])
 if k=='asphalt':
  gain=node('ShaderNodeVectorMath',-130,420);gain.operation='SCALE';L.new(c,gain.inputs[0]);gain.inputs[3].default_value=4.6;c=gain.outputs[0]
  rough=node('ShaderNodeMapRange',-200,100);rough.inputs[3].default_value=.75;rough.inputs[4].default_value=.048;L.new(tx.outputs[1],rough.inputs[0]);L.new(rough.outputs[0],bs.inputs['Roughness'])
  bump=node('ShaderNodeBump',70,-120);bump.inputs['Distance'].default_value=.0055;bump.inputs['Strength'].default_value=.4;L.new(tx.outputs[0],bump.inputs['Height']);L.new(bump.outputs[0],bs.inputs['Normal'])
  bs.inputs['Metallic'].default_value=.18;bs.inputs['Coat Weight'].default_value=.44;bs.inputs['Coat Roughness'].default_value=.156
 elif k=='glass':
  bs.inputs['Alpha'].default_value=.109;bs.inputs['Metallic'].default_value=.68;bs.inputs['Roughness'].default_value=.16
 elif k=='halo':
  clear=node('ShaderNodeBsdfTransparent',350,-520);L.new(clear.outputs[0],out.inputs[0])
 elif k=='snowbank':bs.inputs['Roughness'].default_value=.74
 else:bs.inputs['Roughness'].default_value=.42 if k!='train' else .295;bs.inputs['Metallic'].default_value=.17
 L.new(c,bs.inputs['Base Color']);L.new(c,bs.inputs['Emission Color'])
 scale=node('ShaderNodeMath',80,-320);scale.label='Night light gain';scale.operation='MULTIPLY';scale.inputs[1].default_value=1.55 if k=='print' else 1.07 if k=='board' else 1.36;L.new(energy.outputs['Fac'],scale.inputs[0]);L.new(scale.outputs[0],bs.inputs['Emission Strength'])
 return m
mats={k:shader(k) for k in set(m['material'] for m in D['meshes'])}
def linear(c):return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
raw=np.memmap(ART/'city.bin',mode='r',dtype='<f4')
parents={}
def group(name):
 if name.startswith('Platform'):return 13
 if name.startswith(('WestExit','Guide')):return 1
 if name.startswith(('Zone','Facade','Tower','FarBuildings','Rooftops')):return 2
 if name.startswith('Shop'):return 3
 if name.startswith(('Beam','Train','Rail','TrackSide','Gusset')):return 4
 if name.startswith(('Pavement','SideStreet','Ground','Bank')):return 6
 if name.startswith(('Fleet','People','Car','Stroll')):return 7
 return 5
def mesh(name,p,ids):
 me=bpy.data.meshes.new(name);nn=ids.size
 me.vertices.add(len(p));me.vertices.foreach_set('co',np.ascontiguousarray(p,'f').ravel())
 me.loops.add(nn);me.loops.foreach_set('vertex_index',np.ascontiguousarray(ids,np.int32).ravel())
 me.polygons.add(nn//3);me.polygons.foreach_set('loop_start',np.arange(0,nn,3,dtype=np.int32));me.update()
 return me
for row in D['meshes']:
 name=row['name'];k=row['material'];key=name[:-(len(k)+1)];j=row['offset']//4
 a=raw[j:j+row['count']*12].reshape(-1,12);p=a[:,:3]
 origin=(p.min(axis=0)+p.max(axis=0))*.5
 # Shared positions and independent per-corner UVs and paint. Keep original loop order.
 xyz,ids=np.unique(p,axis=0,return_inverse=True);me=mesh(name,xyz-origin,ids)
 uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',np.ascontiguousarray(a[:,6:8]).ravel())
 hue=me.color_attributes.new(name='Pigment',domain='CORNER',type='FLOAT_COLOR');hue.data.foreach_set('color',np.column_stack((linear(a[:,8:11]),np.ones(len(a),dtype='f'))).ravel())
 e=me.attributes.new('Light','FLOAT','CORNER');e.data.foreach_set('value',np.ascontiguousarray(a[:,11]))
 o=bpy.data.objects.new(name,me);link(o,group(name));o.location=origin.tolist();me.materials.append(mats[k]);o['source_stream']=name;o['metric_center']=origin.tolist()
 if name=='GlowRun_solid':
  glow=mats[k].copy();glow.name='Winter • Warm chase'
  city_actions.marquees(glow);me.materials[0]=glow
 if k=='halo':o.hide_render=True;o.hide_set(True)
 if key not in parents:parents[key]=empty('Move • '+key,group(name),origin.tolist())
 o.parent=parents[key];o.location-=o.parent.location
 if k=='train':city_actions.express(parents[key])
city_actions.commuters(D,parents,empty)
for name,frame in [('中央通り',433),('制動開始',481),('到着',865),('発車',1057)]:
 sc.timeline_markers.new(name,frame=frame)
# Directional grazing and individual store fixtures
for i,l in enumerate(D['lights']):
 ld=bpy.data.lights.new('Street pool %03d'%i,'POINT');ld.energy=l['power']*58;ld.color=tuple(linear(np.asarray(l['rgb'])));ld.shadow_soft_size=.72
 ob=link(bpy.data.objects.new(ld.name,ld),8);ob.location=l['position']
ld=bpy.data.lights.new('Cool evening','SUN');ld.energy=.32;ld.color=(.54,.71,1);ld.angle=.24
o=link(bpy.data.objects.new(ld.name,ld),8);o.rotation_euler=(.48,.36,.3)
# Authoring guides are editable splines and marker empties, not renderable geometry.
for key,pts,z in [('Pedestrian • OSM',D['route'],.17),('Junk • OSM',D['junk'],.18),('Passage • OSM',D['cut'],.18),('Track • OSM',D['bridge'],7.21),('Station • 52 treads',D['station_walk'],.10)]:
 cu=bpy.data.curves.new(key,'CURVE');cu.dimensions='3D';sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for v,p in zip(sp.points,pts):v.co=(p[0],p[1],z+(p[2] if len(p)==3 else 0),1)
 ob=link(bpy.data.objects.new(key,cu),10);ob.hide_render=True
for i,(x,y,z,t) in enumerate(D['spawns']):o=empty('Spawn %02d'%i,10,(x,y,z));o.rotation_euler.z=radians(-t);o.empty_display_type='ARROWS'
for i,(x,y) in enumerate(D['shops']):empty('Interior %02d'%i,10,(x,y,.13))
rng=random.Random(8429);verts=[];widths=[]
# Bucket roofs into 8 m squares for exact polygon exclusion even without external modules.
roofs={}
for ring in D['roofs']:
 X,Y=zip(*ring)
 for u in range(floor(min(X)/8),floor(max(X)/8)+1):
  for v in range(floor(min(Y)/8),floor(max(Y)/8)+1):roofs.setdefault((u,v),[]).append(list(zip(ring,ring[1:]+ring[:1])))
def inside(x,y,edges):
 state=False
 for (a,b),(c,d) in edges:
  if (b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b):state=not state
 return state
for _ in range(196000):
 x0,x1,y0,y1=(-92,159,-46,105) if _<112000 else (-95,52,105,300)
 x=rng.uniform(x0,x1);y=rng.uniform(y0,y1);z=rng.uniform(.18,20)
 if abs(y-24.45+.103*x)<5.41:continue
 if any(inside(x,y,r) for r in roofs.get((floor(x/8),floor(y/8)),[])):continue
 verts.append((x,y,z))
 widths.append(.005+.0125*rng.random()**2)
sm=bpy.data.meshes.new('Snow points');sm.from_pydata(verts,[],[]);sm.update()
size=sm.attributes.new('radius','FLOAT','POINT');size.data.foreach_set('value',np.array(widths,dtype='f'))
snow=link(bpy.data.objects.new('Flurries • 36 s',sm),11)
m=bpy.data.materials.new('Ice specks');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
bs.inputs['Emission Color'].default_value=(.72,.85,1,1);bs.inputs['Emission Strength'].default_value=1.5
sm.materials.append(m);snow.visible_shadow=False;snow.visible_diffuse=False;snow.visible_glossy=False
# Procedural snow with a complete loop on the rail master period.
ng=bpy.data.node_groups.new('Snowfall • 36 seconds','GeometryNodeTree')
for io in ['INPUT','OUTPUT']:ng.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
def geo(kind,x,y):
 n=ng.nodes.new(kind);n.location=(x,y);return n
def connect(src,dst,k):ng.links.new(src,dst.inputs[k])
def calc(mode,one,two,x,y):
 n=geo('ShaderNodeMath',x,y);n.operation=mode
 for i,f in enumerate([one,two]):
  if isinstance(f,(float,int)):n.inputs[i].default_value=f
  else:connect(f,n,i)
 return n.outputs[0]
entry=geo('NodeGroupInput',-1050,770);exitnode=geo('NodeGroupOutput',1280,800)
timer=geo('GeometryNodeInputSceneTime',-1360,115);pos=geo('GeometryNodeInputPosition',-1320,400)
xyz=geo('ShaderNodeSeparateXYZ',-1110,480);connect(pos.outputs[0],xyz,0)
height=calc('SUBTRACT',timer.outputs['Frame'],433,-1100,172)
step=calc('MULTIPLY',height,20/864.,-867,230)
phase=calc('SUBTRACT',xyz.outputs['Z'],step,-630,338)
wrap=calc('FLOORED_MODULO',phase,20.,-418,338)
new=geo('ShaderNodeCombineXYZ',-175,572)
for i in [0,1]:connect(xyz.outputs[i],new,i)
connect(wrap,new,2)
move=geo('GeometryNodeSetPosition',206,770);connect(entry.outputs[0],move,'Geometry');connect(new.outputs[0],move,'Position')
# Avoid near-eye particles even when the render camera changes.
cam=geo('GeometryNodeInputActiveCamera',-648,-465);loc=geo('GeometryNodeObjectInfo',-438,-434);connect(cam.outputs[0],loc,'Object')
distcam=geo('ShaderNodeVectorMath',-116,-368);distcam.operation='DISTANCE';connect(loc.outputs['Location'],distcam,0);connect(new.outputs[0],distcam,1)
hide=calc('LESS_THAN',distcam.outputs['Value'],.94,121,-397)
visible=calc('SUBTRACT',1,hide,313,-304)
r=geo('GeometryNodeInputNamedAttribute',123,-111);r.data_type='FLOAT';r.inputs['Name'].default_value='radius'
radius=calc('MULTIPLY',r.outputs[0],visible,491,-167)
scale=geo('ShaderNodeCombineXYZ',707,12);connect(radius,scale,0);connect(radius,scale,1);connect(calc('MULTIPLY',radius,1.55,508,-380),scale,2)
ice=geo('GeometryNodeMeshIcoSphere',294,410);ice.inputs['Subdivisions'].default_value=1
surface=geo('GeometryNodeSetMaterial',563,411);surface.inputs['Material'].default_value=m;connect(ice.outputs[0],surface,'Geometry')
instances=geo('GeometryNodeInstanceOnPoints',953,747);connect(move.outputs[0],instances,'Points');connect(surface.outputs[0],instances,'Instance');connect(scale.outputs[0],instances,'Scale')
connect(instances.outputs[0],exitnode,0)
modifier=snow.modifiers.new(name='Snowfall',type='NODES');modifier.node_group=ng
def station_xyz(u,v,z):
 a=-atan(.103);return [4+u*cos(a)-v*sin(a),24.02+u*sin(a)+v*cos(a),z]
extra=[
 dict(name='ホーム・進入',eye=station_xyz(141,-5.84,9.88),target=station_xyz(127,-3.88,10.16),lens=22,time=32.4),
 dict(name='修理台',eye=[97.31695,-2.74139,1.68],target=[95.9118,-1.043,1.31],lens=26.5),
 dict(name='高架脇',eye=[-11.12,17.07,1.64],target=[-34,24.29,3.33],lens=26),
 dict(name='案内板・正面一米',eye=[120.5,10.485,1.60],target=[120.5,9.485,1.50],lens=13.3),
 dict(name='出現地点',eye=[126,11.4,1.64],target=[116.0,10.88,2.63],lens=23),
 dict(name='中央通り・南望',eye=[10.02,58.4,1.6],target=[3.03,15,8.81],lens=27),
 dict(name='電気街全景',eye=[132,-72,80],target=[4,23,0],lens=32),
 dict(name='券売機',eye=[123.9,.83,1.6],target=[128.6,2.26,1.68],lens=25.8),
 dict(name='古書売場',eye=[124.98,-5.15,1.6],target=[128.7,-3.01,1.48],lens=25.8),
 dict(name='計測器と基板',eye=[96.03756,-2.21484,1.72],target=[96.0128,-.994,1.21],lens=24),
 dict(name='試聴卓',eye=[99.06476,-1.89732,1.68],target=[100.41,-.205,1.33],lens=26)]
extra.extend([
 dict(name='ホーム・飲料棚',eye=station_xyz(118.45,-6.06,9.88),target=station_xyz(123,-9.15,9.60),lens=24),
 dict(name='構内・喫茶席',eye=[145.5,18.63,1.6],target=[151.04,20.1,1.61],lens=24),
 dict(name='駅務窓口',eye=[135.13,11.37,1.6],target=[134.78,16.83,1.945],lens=23),
 dict(name='音響機器・奥',eye=[-48.6956,48.0641,1.715],target=[-49.9008,50.6079,1.16],lens=24),
 dict(name='カメラ売場',eye=[37.3797,2.2071,1.665],target=[38.5456,3.9164,1.167],lens=25),
 dict(name='技術書',eye=[-32.2489,47.2081,1.705],target=[-30.6408,50.8419,1.159],lens=25),
 dict(name='ホーム・駅名',eye=station_xyz(140.35,-5.38,9.88),target=station_xyz(142.18,-10.69,10.11),lens=22)])
for i,v in enumerate(D['views']+extra):
 ca=bpy.data.cameras.new(v['name']);ca.lens=v.get('lens',24.3 if i==5 else 25.8);ca.clip_start=.055;ca.clip_end=510
 ob=link(bpy.data.objects.new('%02d • '%i+v['name'],ca),9);ob.location=v['eye'];ob.rotation_euler=(Vector(v['target'])-Vector(v['eye'])).to_track_quat('-Z','Y').to_euler()
 ob['preview_seconds']=v.get('time',18.0)
 legacy=i if i<15 else i-8 if i>=23 else -1
 if legacy in (0,1,2,3,6,7,8,10,11,14,15,16,17,20,24,25,26,27):
  ca.dof.use_dof=True;ca.dof.aperture_fstop=5 if legacy in (7,11,14,16,24,25,26,27) else 3.2;ca.dof.focus_distance=min(math.dist(v['eye'],v['target']),19.5)
 if i==17:sc.camera=ob
sc.frame_set(433)
tt=bpy.data.texts.new('START HERE.txt');tt.write('電気街口から ジャンク通りへ ｜ 1単位=1m。部屋・車両・筐体は Move の親で移動。カメラは09。15〜19は北部周回。各面 UVMap / Pigment / Light を編集。単独点検はコレクションで表示切替。列車は60秒・865〜1057停車。雪は36秒。20〜22は新しい店内。Patrol と Pivot で歩行を編集。Warm chase の UVMap と5秒周期の時計で縁電球を制御。雪は11番のジオメトリノード。\n'+'\n'.join(D['credits'])+'\n変更履歴・ライセンスは geo/ を参照。')
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  s=area.spaces.active;s.region_3d.view_perspective='CAMERA';s.clip_end=620;s.overlay.show_overlays=False;s.shading.color_type='TEXTURE'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ART/'Akihabara.blend'),compress=True)
print('SAVED',len(sc.objects))

