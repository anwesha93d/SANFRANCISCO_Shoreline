import bpy
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\animated_mute_swan.glb')
print('ACTIONS',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
print('OBJECTS',[(o.name,o.type) for o in bpy.context.scene.objects][:20])
from mathutils import Vector
for o in bpy.context.scene.objects:
 if o.type=='MESH':
  bb=[o.matrix_world@Vector(v) for v in o.bound_box];print('MESHBOUNDS',o.name,[(min(v[i] for v in bb),max(v[i] for v in bb)) for i in range(3)],'hidden',o.hide_render,'mats',[m.name for m in o.data.materials])
