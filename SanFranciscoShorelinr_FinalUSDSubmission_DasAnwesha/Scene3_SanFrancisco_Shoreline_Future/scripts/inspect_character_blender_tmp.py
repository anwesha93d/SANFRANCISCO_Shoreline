import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
bpy.ops.wm.usd_import(filepath=p)
for o in bpy.data.objects:
 print('OBJ',o.name,o.type,'PARENT',o.parent.name if o.parent else None,'DIM',list(o.dimensions),'WORLD_SCALE',list(o.matrix_world.to_scale()))
 if o.type=='ARMATURE':
  print('BONES',len(o.data.bones),[(b.name,b.parent.name if b.parent else None) for b in list(o.data.bones)[:12]])
