import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_prototype.blend')
bpy.ops.object.select_all(action='DESELECT')
orig=bpy.data.objects['World']
def pick(o):
 o.select_set(True)
 for c in o.children: pick(c)
pick(orig)
bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=32; bpy.context.scene.render.fps=30
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_export.usdc'
bpy.ops.wm.usd_export(filepath=out,selected_objects_only=True,export_animation=True,export_materials=True,export_armatures=True,export_textures_mode='NEW',relative_paths=True,root_prim_path='/Character')
print('EXPORTED',out)
