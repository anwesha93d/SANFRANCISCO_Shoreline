import bpy,sys
from mathutils import Vector
mode=sys.argv[-1]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\animated_mute_swan.glb')
extra=bpy.data.objects.get('Icosphere')
if extra:bpy.data.objects.remove(extra,do_unlink=True)
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');arm.animation_data.action=bpy.data.actions[mode]
scene=bpy.context.scene;scene.frame_start=0;scene.frame_end=25 if mode=='Walk' else 15;scene.render.fps=24
target=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\rigged_swan_'+mode.lower()+'.usdc'
bpy.ops.wm.usd_export(filepath=target,export_animation=True,export_armatures=True,export_materials=True,root_prim_path='/Swan')
scene.frame_set(8 if mode=='Fly' else 5)
bpy.ops.object.camera_add(location=(3,-4,2.6));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.5))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.5
bpy.ops.object.light_add(type='AREA',location=(1,-2,5));bpy.context.object.data.energy=700;bpy.context.object.data.size=7
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.world.color=(.4,.4,.4);scene.render.image_settings.file_format='PNG';scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\rigged_swan_'+mode.lower()+'_preview.png';bpy.ops.render.render(write_still=True)
