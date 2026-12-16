"""Street photograph for the r6 package, entirely in Cycles; no post-edits."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
base=Path(__file__).resolve().parents[1]
if Path(sys.executable).name.startswith('python'):
 bpy.ops.wm.open_mainfile(filepath=str(base/'art/Akihabara.blend'))
s=bpy.context.scene;s.frame_set(433)
s.render.threads_mode='FIXED';s.render.threads=4;s.render.use_persistent_data=True
s.cycles.samples=12;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.max_bounces=4
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=97
c=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith('17 '))
s.camera=c;c.data.dof.use_dof=False
c.location=(-74.4,174.9,1.6);c.data.lens=20.8
c.rotation_euler=(Vector((-72.7,186,2.94))-c.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath=str(base/'checks/Akihabara-r6-Street.jpg')
bpy.ops.render.render(write_still=True)
