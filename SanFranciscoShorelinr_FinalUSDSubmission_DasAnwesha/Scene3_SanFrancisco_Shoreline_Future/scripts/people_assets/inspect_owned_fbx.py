import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
path=r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN_FINAL\Source\FBX\Walks\In_Place\Walk_06_Look_Around_Loop_IP.fbx'
bpy.ops.import_scene.fbx(filepath=path)
for o in bpy.data.objects:
 print('OBJECT',o.name,o.type,'parent',o.parent.name if o.parent else None)
 if o.type=='ARMATURE':
  print('BONES',len(o.data.bones), [(b.name,b.parent.name if b.parent else '') for b in o.data.bones])
for a in bpy.data.actions: print('ACTION',a.name,list(a.frame_range))
