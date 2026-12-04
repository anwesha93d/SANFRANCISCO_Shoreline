import bpy,math,sys
from mathutils import Vector
mode=sys.argv[-1]
if mode not in ('wing','walk'):raise RuntimeError('Specify wing or walk after --')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\swan_model_real.glb')
scene=bpy.context.scene;scene.frame_start=0;scene.frame_end=400;scene.render.fps=60
groups={}
for side,sign in (('L',-1),('R',1)):
 e=bpy.data.objects.new('Swan_%s_%s_Control'%(mode,side),None);scene.collection.objects.link(e)
 e.location=(0.,sign*.145,.49) if mode=='wing' else (0.,sign*.105,.29)
 groups[sign]=e
selected=[]
for o in list(scene.objects):
 if o.type!='MESH':continue
 name=o.name.lower()
 matches=any(s in name for s in (('folded wing','wing covert','flight feather') if mode=='wing' else ('tibiotarsus','bird toe','toe scale','interdigital web','tarsal receiving')))
 if not matches:continue
 center=sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8.;sign=1 if center.y>0 else -1
 matrix=o.matrix_world.copy();o.parent=groups[sign];o.matrix_world=matrix;selected.append((o.name,sign))
print('GROUPED',mode,len(selected),sum(s<0 for n,s in selected),sum(s>0 for n,s in selected))
for sign,ctrl in groups.items():
 if mode=='wing':
  for frame,angle in ((0,0),(60,0),(110,27),(160,55),(210,55),(260,40),(320,4),(400,0)):
   ctrl.rotation_euler.x=math.radians(sign*angle);ctrl.keyframe_insert(data_path='rotation_euler',frame=frame)
 else:
  for frame in range(0,401,10):
   ctrl.rotation_euler.y=math.radians(sign*13.*math.sin(2*math.pi*frame/72.));ctrl.keyframe_insert(data_path='rotation_euler',frame=frame)
target=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\past_swan_'+mode+'.usdc'
bpy.ops.wm.usd_export(filepath=target,export_animation=True,export_materials=True,root_prim_path='/Swan')
scene.frame_set(180 if mode=='wing' else 18)
bpy.ops.object.camera_add(location=(2,-3,1.8));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.5))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.1
bpy.ops.object.light_add(type='AREA',location=(1,-2,4));scene.objects.active if False else None;bpy.context.object.data.energy=500;bpy.context.object.data.size=5
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.world.color=(.4,.4,.4);scene.render.image_settings.file_format='PNG';scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\swan_'+mode+'_preview.png';bpy.ops.render.render(write_still=True)
