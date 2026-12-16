"""Inspect the evaluated Blender geometry, in memory only. No changes are saved."""
import bpy,json,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=bpy.context.scene
o=next(v for v in s.objects if v.data and v.data.name=='Snow points')
ng=o.modifiers[0].node_group
output=next(n for n in ng.nodes if n.type=='GROUP_OUTPUT')
origin=output.inputs[0].links[0].from_socket
real=ng.nodes.new('GeometryNodeRealizeInstances')
ng.links.new(origin,real.inputs[0]);ng.links.new(real.outputs[0],output.inputs[0])
n=len(o.data.vertices)
def evaluated(frame):
 s.frame_set(frame);dep=bpy.context.evaluated_depsgraph_get()
 ev=o.evaluated_get(dep);source=ev.to_mesh()
 try:
  a=np.empty(len(source.vertices)*3,dtype='f')
  source.vertices.foreach_get('co',a)
  assert len(a)==n*36
  a=a.reshape(n,12,3).astype('f8')
  return a.mean(axis=1),a.ptp(axis=1) if hasattr(a,'ptp') else np.ptp(a,axis=1)
 finally:ev.to_mesh_clear()
a,ext=evaluated(433);b,_=evaluated(457);c,_=evaluated(1297)
move=(a[:,2]-b[:,2]+10)%20-10
err=np.max(np.abs(move-20/36))
near=np.linalg.norm(a-np.array(s.camera.location),axis=1)<.94
assert np.max(np.abs(a[:,:2]-b[:,:2]))<.00005 and err<.00005
assert np.max(np.abs(a-c))<.00005 and np.max(ext[:,:2])<.04
assert not np.any(np.abs(a[:,1]-24.45+.103*a[:,0])<5.409)
north=int((a[:,1]>108).sum());assert north>1000
out=dict(passed=True,north_count=north,count=n,measured_fall_m_s=float(np.mean(move)),max_error_m=float(err),period_s=36,
 max_loop_error_m=float(np.max(np.abs(a-c))),bridge_clear=True,still_scene_frame=433)
(ROOT/'checks/weather.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)

