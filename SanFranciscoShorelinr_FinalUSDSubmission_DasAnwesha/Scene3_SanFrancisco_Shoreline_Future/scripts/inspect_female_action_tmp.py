import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_female.blend')
for a in bpy.data.actions: print('ACTION',a.name,tuple(a.frame_range), [(s.identifier,s.target_id_type) for s in a.slots])
for o in bpy.data.objects:
 if o.type=='ARMATURE': print('ARM',o.name,'ACTION',o.animation_data.action.name if o.animation_data and o.animation_data.action else None, 'SLOT',o.animation_data.action_slot.identifier if o.animation_data and o.animation_data.action_slot else None)
