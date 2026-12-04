import bpy, math
from mathutils import Vector, Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
model=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
clip=r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking_WithInPlace.fbx'
bpy.ops.wm.usd_import(filepath=model)
target=next(o for o in bpy.data.objects if o.type=='ARMATURE')
parts=[o for o in bpy.data.objects if o.type=='MESH']
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=clip)
new=set(bpy.data.objects)-before
source=next(o for o in new if o.type=='ARMATURE')
for o in new: o.hide_render=True
if target.animation_data: target.animation_data_clear()
mapping={'Hip':'Hips','Waist':'Spine','Spine01':'Spine1','Spine02':'Spine2','Head':'Head',
 'L_Clavicle':'LeftShoulder','L_Upperarm':'LeftArm','L_Forearm':'LeftForeArm','L_Hand':'LeftHand',
 'R_Clavicle':'RightShoulder','R_Upperarm':'RightArm','R_Forearm':'RightForeArm','R_Hand':'RightHand',
 'L_Thigh':'LeftUpLeg','L_Calf':'LeftLeg','L_Foot':'LeftFoot','L_ToeBase':'LeftToeBase',
 'R_Thigh':'RightUpLeg','R_Calf':'RightLeg','R_Foot':'RightFoot','R_ToeBase':'RightToeBase'}
mapping={t:'mixamorig:'+v for t,v in mapping.items()}
for t,s in mapping.items():
 assert target.pose.bones.get(t) and source.pose.bones.get(s),(t,s)
for frame in range(1,33):
 bpy.context.scene.frame_set(frame)
 for t,s in mapping.items():
  tb=target.pose.bones[t]; sb=source.pose.bones[s]
  wt=(target.matrix_world.to_quaternion() @ tb.bone.matrix_local.to_quaternion()).normalized()
  ws=(source.matrix_world.to_quaternion() @ sb.bone.matrix_local.to_quaternion()).normalized()
  align=wt.inverted() @ Quaternion((0,0,1),math.pi/2) @ ws
  tb.rotation_mode='QUATERNION'; tb.rotation_quaternion=align @ sb.matrix_basis.to_quaternion() @ align.inverted()
  tb.keyframe_insert(data_path='rotation_quaternion',frame=frame)
 print('FRAME',frame,'legL',target.pose.bones['L_Thigh'].rotation_quaternion[:], 'legR',target.pose.bones['R_Thigh'].rotation_quaternion[:])
bpy.context.scene.frame_set(1)
deps=bpy.context.evaluated_depsgraph_get(); coords=[]
for p in parts:
 e=p.evaluated_get(deps)
 coords.extend([e.matrix_world @ Vector(c) for c in e.bound_box])
mins=[min(v[i] for v in coords) for i in range(3)]; maxs=[max(v[i] for v in coords) for i in range(3)]
print('BOUNDS',mins,maxs)
center=Vector(tuple((a+b)*.5 for a,b in zip(mins,maxs)))
bpy.ops.object.camera_add(location=center+Vector((0,-6,0)))
cam=bpy.context.object; cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=2.6
scene=bpy.context.scene; scene.camera=cam; scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.color_type='MATERIAL'; scene.render.resolution_x=400; scene.render.resolution_y=400; scene.render.resolution_percentage=100
for frame in (1,8,16,24):
 scene.frame_set(frame); scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_frame%02d.png'%frame; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_prototype.blend')
