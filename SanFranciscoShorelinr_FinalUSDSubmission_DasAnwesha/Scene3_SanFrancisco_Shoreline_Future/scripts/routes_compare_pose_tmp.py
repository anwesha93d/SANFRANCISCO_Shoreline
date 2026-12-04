import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd')
target=next(o for o in bpy.data.objects if o.type=='ARMATURE')
bpy.ops.import_scene.fbx(filepath=r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking_WithInPlace.fbx')
source=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o!=target)
bpy.context.scene.frame_set(1)
for arm,names in ((target,['Hip','L_Clavicle','L_Upperarm','L_Forearm','L_Hand','L_Thigh','L_Calf','L_Foot']),(source,['mixamorig:Hips','mixamorig:LeftShoulder','mixamorig:LeftArm','mixamorig:LeftForeArm','mixamorig:LeftHand','mixamorig:LeftUpLeg','mixamorig:LeftLeg','mixamorig:LeftFoot'])):
 print('RIG',arm.name,'world',arm.matrix_world)
 for n in names:
  b=arm.data.bones[n]; pb=arm.pose.bones[n]
  print('BONE',n,'REST',tuple(round(x,3) for x in arm.matrix_world@b.head_local),'to',tuple(round(x,3) for x in arm.matrix_world@b.tail_local),'POSE',tuple(round(x,3) for x in arm.matrix_world@pb.head),'to',tuple(round(x,3) for x in arm.matrix_world@pb.tail))
