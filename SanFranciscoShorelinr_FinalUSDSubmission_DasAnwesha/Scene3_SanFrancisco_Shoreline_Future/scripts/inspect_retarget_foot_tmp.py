import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend')
o=bpy.data.objects['Party_M_0001.002']
for frame in range(1,33,4):
 bpy.context.scene.frame_set(frame)
 print('FRAME',frame)
 for n in ('L_Foot','R_Foot','L_ToeBase','R_ToeBase'):
  p=o.pose.bones[n];v=o.matrix_world@p.head;print(n,tuple(round(x,3) for x in v))
