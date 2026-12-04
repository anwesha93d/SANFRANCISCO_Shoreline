import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_prototype.blend')
for k in bpy.ops.wm.usd_export.get_rna_type().properties:
 print('EXPORTOPT',k.identifier, k.type)
