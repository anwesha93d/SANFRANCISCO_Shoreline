import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\CesiumMan.glb')
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE':
        print('BONES', [(b.name, b.parent.name if b.parent else None) for b in obj.data.bones])
        print('ACTION', obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None)
for action in bpy.data.actions:
    print('ACTION', action.name, list(action.frame_range))
