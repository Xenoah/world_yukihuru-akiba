import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if Path(sys.executable).name.startswith('python'):
 bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/Akihabara.blend'))
 bpy.context.scene.cycles.use_denoising=True
 bpy.context.scene.cycles.denoiser='OPENIMAGEDENOISE'
 bpy.context.scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
 bpy.context.scene.render.threads_mode='FIXED'
 bpy.context.scene.render.threads=4
s=bpy.context.scene;args=sys.argv[sys.argv.index('--')+1:]
width,samples,tag=int(args[0]),int(args[1]),args[2]
s.render.resolution_x=width;s.render.resolution_y=int(round(width*9/16));s.render.resolution_percentage=100;s.cycles.samples=samples
s.render.use_persistent_data=True
for a in args[3:]:
 c=sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)[int(a)]
 s.frame_set(round(c.get('preview_seconds',18)*s.render.fps)+1)
 s.camera=c;s.render.filepath=str(ROOT/'checks'/tag/(a.zfill(2)+'.png'))
 bpy.ops.render.render(write_still=True)

