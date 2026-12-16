"""Open a saved Blender project separately and compare every corner with the source data."""
import bpy,math,json,numpy as np,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT/'tools'))
import mobility
source=ROOT/'art/city.bin'
data=json.loads((ROOT/'art/city.json').read_text(encoding='utf-8'))
raw=np.memmap(source,mode='r',dtype='<f4')
scene=bpy.context.scene
assert scene.unit_settings.system=='METRIC' and scene.unit_settings.scale_length==1
assert bpy.data.filepath and scene.render.fps==24 and scene.frame_end==1440
scene.frame_set(433)
meshes={o.get('source_stream'):o for o in scene.objects if o.get('source_stream')}
assert len(meshes)==len(data['meshes'])
def read(arr,key,nchan=1,dt=np.float32):
 a=np.empty((len(arr),nchan),dtype=dt);arr.foreach_get(key,a.ravel());return a
def error(key,d):
 errors[key]=max(errors.get(key,0),float(np.max(np.abs(d))))
errors={};num=0;trains=[];materials=set()
for m in data['meshes']:
 o=meshes[m['name']];mat=m['material'];n=m['count'];j=m['offset']//4
 a=raw[j:j+n*12].reshape(-1,12)
 me=o.data;assert o.parent and len(me.loops)==n and len(me.polygons)==n//3
 assert me.materials[0].name==('Winter • Warm chase' if m['name']=='GlowRun_solid' else 'Winter • '+mat)
 materials.add(mat)
 idx=read(me.loops,'vertex_index',1,np.int32).ravel()
 tr=np.asarray(o.matrix_world)
 if m['name'].startswith('Stroll'):
  # Remove only the patrol and joint transforms. The model-space parent and
  # per-stream offsets must still reconstruct the independent source vertices.
  tr=np.asarray(o.parent.matrix_basis @ o.matrix_basis)
 pos=read(me.vertices,'co',3)[idx]@tr[:3,:3].T+tr[:3,3]
 if mat=='train':
  trains.append(o);pos-=np.array(mobility.offset(18))
 error('position_m',pos-a[:,:3])
 error('uv',read(me.uv_layers['UVMap'].data,'uv',2)-a[:,6:8])
 error('emission',read(me.attributes['Light'].data,'value')[:,0]-a[:,11])
 c=a[:,8:11];c=np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
 error('color_linear',read(me.color_attributes['Pigment'].data,'color',4)[:,:3]-c)
 num+=n
assert errors['position_m']<.0001 and max(errors[k] for k in ['emission','color_linear','uv'])<.00001
assert len(trains)==1
clock=next(n for n in meshes['GlowRun_solid'].data.materials[0].node_tree.nodes if n.type=='VALUE' and 'Warm bulbs' in n.label)
for frame in (1,31,61,91,151):
 scene.frame_set(frame)
 assert abs(clock.outputs[0].default_value-((frame-1)%120)/120.)<1e-5
t=trains[0].parent;scene.frame_set(1);base=t.matrix_world.translation.copy()
frames={}
for frame in (1,217,433,481,649,864,865,961,1057,1121,1322,1440,1442):
 scene.frame_set(frame);distance=t.matrix_world.translation-base
 error('train_m',np.asarray(distance)-np.array(mobility.offset((frame-1)/24)))
 frames[frame]=list(distance)
assert errors['train_m']<.00012
for frame in range(1,1441,47):
 scene.frame_set(frame)
 for person in data['walkers']:
  ob=bpy.data.objects['Patrol • '+person['name']]
  pos,yaw,amp=mobility.walk(person,(frame-1)/24)
  error('patrol_m',np.asarray(ob.location)-pos)
  error('turn_rad',math.remainder(ob.rotation_euler.z-yaw,math.tau))
  for part,gain in zip(('legL','legR','armL','armR'),(.39,-.39,-.31,.31)):
   pivot=bpy.data.objects['Pivot • '+person['name']+' '+part]
   error('swing_rad',pivot.rotation_euler.y-amp*gain)
assert errors['patrol_m']<.029 and errors['turn_rad']<.015 and errors['swing_rad']<.04,errors
scene.frame_set(433)
cameras=sorted([o for o in scene.objects if o.type=='CAMERA'],key=lambda o:o.name)
for v,cam in zip(data['views'],cameras):
 error('eye_m',np.array(cam.location)-v['eye'])
 aim=cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
 error('gaze',np.array(aim)-np.array((Vector(v['target'])-Vector(v['eye'])).normalized()))
assert max(errors['eye_m'],errors['gaze'])<.00002
assert len(cameras)>=len(data['views']) and len([o for o in scene.objects if o.type=='LIGHT'])==len(data['lights'])+1
images={}
for im in bpy.data.images:
 if im.type!='IMAGE':continue
 assert im.packed_file and im.colorspace_settings.name=='sRGB' and im.alpha_mode=='CHANNEL_PACKED'
 digest=hashlib.sha256(im.packed_file.data).hexdigest()
 assert digest==hashlib.sha256((ROOT/'Unity/Assets/City/Textures'/im.name).read_bytes()).hexdigest()
 images[im.name]=dict(sha256=digest,dimensions=list(im.size))
assert len(images)==3
guide=meshes['Guide_board'];assert guide.parent and len(guide.data.polygons)==2
report=dict(passed=True,blender=bpy.app.version_string,world_units='m',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
 corners=num,triangles=num//3,mesh_streams=len(meshes),scene_objects=len(scene.objects),editable_parent_groups=len({o.parent.name for o in meshes.values()}),
 authoring_curves=len([o for o in scene.objects if o.type=='CURVE']),materials=sorted(materials),
 reference_lights=len(data['lights'])+1,train_offsets_m=frames,packed_sRGB=images,max_abs_errors=errors,
 cameras=[dict(name=c.name,eye=list(c.location),lens_mm=c.data.lens) for c in cameras],
 animated_snow_points=len(bpy.data.meshes['Snow points'].vertices))
(ROOT/'checks/blender.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('BLENDER VERIFIED',num,errors)

