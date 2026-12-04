import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
bpy.ops.wm.usd_import(filepath=p)
for o in bpy.data.objects:
 if o.type=='ARMATURE':
  print('RIG',o.name, 'MATWORLD',o.matrix_world)
  for b in o.data.bones: print('TBONE',b.name,b.parent.name if b.parent else 'None')
