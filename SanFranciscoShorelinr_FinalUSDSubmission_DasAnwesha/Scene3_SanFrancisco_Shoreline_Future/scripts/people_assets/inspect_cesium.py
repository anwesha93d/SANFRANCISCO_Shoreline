import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\CesiumMan.glb')
print('SCENE FPS', bpy.context.scene.render.fps, 'START', bpy.context.scene.frame_start, 'END', bpy.context.scene.frame_end)
for o in bpy.data.objects:
 print('OBJECT',o.name,o.type,'PARENT',o.parent.name if o.parent else None,'ACTION',o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
for a in bpy.data.actions:
 print('ACTION',a.name,'RANGE',list(a.frame_range))
