import bpy
files=[r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking_WithInPlace.fbx',r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking.fbx',r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN_FINAL\Source\FBX\Walks\In_Place\Walk_06_Look_Around_Loop_IP.fbx']
for f in files:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 print('FILE',f)
 bpy.ops.import_scene.fbx(filepath=f)
 for o in bpy.data.objects:
  print('OBJ',o.name,o.type,'PARENT',o.parent.name if o.parent else None,'BOUND',list(o.dimensions),'ACTION',o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
  if o.type=='ARMATURE': print('BONES',len(o.data.bones),[(b.name,b.parent.name if b.parent else None) for b in o.data.bones])
 for a in bpy.data.actions: print('ACTION',a.name,tuple(a.frame_range))
