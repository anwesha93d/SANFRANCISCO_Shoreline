import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_female.blend')
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if o.type=='ARMATURE': print('RIG',o.name,'action',o.animation_data.action.name if o.animation_data and o.animation_data.action else 'none','parent',o.parent.name if o.parent else 'none')
orig=bpy.data.objects['World']
def pick(o):
 o.select_set(True)
 for c in o.children: pick(c)
pick(orig)
bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=32; bpy.context.scene.render.fps=30
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_female_export.usdc'
bpy.ops.wm.usd_export(filepath=out,selected_objects_only=True,export_animation=True,export_materials=True,export_armatures=True,export_textures_mode='NEW',relative_paths=True,root_prim_path='/Character')
print('EXPORTED',out)
