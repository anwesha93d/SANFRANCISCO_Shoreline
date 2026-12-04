"""Prepare licensed Rocketbox avatars for use by the waterfront preview script."""
import bpy,sys,os
source,target=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
keep={'Rig','Body','Hair','Outfit_original','Skin_original','Shoes'}
for o in list(bpy.data.objects):
 if o.name not in keep:bpy.data.objects.remove(o,do_unlink=True)
rig=bpy.data.objects['Rig']
rig.animation_data.action=bpy.data.actions['Talk']
bpy.context.scene.frame_start=0
bpy.context.scene.frame_end=500
bpy.context.scene.render.fps=24
os.makedirs(os.path.dirname(target),exist_ok=True)
bpy.ops.wm.usd_export(filepath=target,export_animation=True,export_materials=True,overwrite_textures=True,export_armatures=True,export_shapekeys=False,root_prim_path='/Visitor')
print('EXPORTED',target)
