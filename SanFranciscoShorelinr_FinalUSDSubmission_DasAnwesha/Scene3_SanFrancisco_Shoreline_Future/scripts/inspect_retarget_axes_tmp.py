import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend')
src=bpy.data.objects['Armature']; dst=bpy.data.objects['Party_M_0001.002']
bpy.context.scene.frame_set(1)
for o,n in [(src,'mixamorig:LeftArm'),(src,'mixamorig:LeftForeArm'),(dst,'L_Upperarm'),(dst,'L_Forearm')]:
 b=o.data.bones[n];p=o.pose.bones[n]
 print(o.name,n,'REST',tuple(round(v,2) for v in (o.matrix_world.to_3x3()@(b.tail_local-b.head_local)).normalized()),'POSE',tuple(round(v,2) for v in (o.matrix_world.to_3x3()@(p.tail-p.head)).normalized()),'Q',tuple(round(v,2) for v in p.rotation_quaternion))
