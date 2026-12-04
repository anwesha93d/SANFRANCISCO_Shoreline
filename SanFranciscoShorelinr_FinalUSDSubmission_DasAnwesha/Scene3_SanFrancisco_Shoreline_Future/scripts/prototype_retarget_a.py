import bpy, math, sys
from mathutils import Vector,Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking_WithInPlace.fbx')
src=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for o in bpy.data.objects:
 if o.type=='MESH': o.hide_render=True
female='female' in sys.argv
asset=(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd' if female else r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd')
bpy.ops.wm.usd_import(filepath=asset)
dst=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o!=src)
mat=bpy.data.materials.new('Preview');mat.diffuse_color=(.65,.65,.65,1);mat.use_nodes=True
for o in bpy.data.objects:
 if o.type=='MESH' and 'Beta_' not in o.name:
  o.data.materials.clear();o.data.materials.append(mat)
if dst.animation_data: dst.animation_data_clear()
mp={'Hip':'Hips','Waist':'Spine','Spine01':'Spine1','Spine02':'Spine2','Head':'Head','L_Clavicle':'LeftShoulder','R_Clavicle':'RightShoulder','L_Upperarm':'LeftArm','R_Upperarm':'RightArm','L_Forearm':'LeftForeArm','R_Forearm':'RightForeArm','L_Hand':'LeftHand','R_Hand':'RightHand','L_Thigh':'LeftUpLeg','R_Thigh':'RightUpLeg','L_Calf':'LeftLeg','R_Calf':'RightLeg','L_Foot':'LeftFoot','R_Foot':'RightFoot','L_ToeBase':'LeftToeBase','R_ToeBase':'RightToeBase'}
scene=bpy.context.scene
for frame in range(1,33):
 scene.frame_set(frame)
 for pb in dst.pose.bones: pb.matrix_basis.identity()
 bpy.context.view_layer.update()
 for bn,source in mp.items():
  sp=src.pose.bones['mixamorig:'+source]; dp=dst.pose.bones[bn]
  so=(src.matrix_world @ sp.matrix).to_quaternion(); sr=(src.matrix_world @ src.data.bones[sp.name].matrix_local).to_quaternion()
  tr=(dst.matrix_world @ dst.data.bones[bn].matrix_local).to_quaternion()
  align=Quaternion(Vector((0,0,1)),math.pi/2)
  want=dst.matrix_world.to_quaternion().inverted() @ align @ so @ sr.inverted() @ align.inverted() @ tr
  mat=want.to_matrix().to_4x4();mat.translation=dp.matrix.translation; dp.matrix=mat
  dp.rotation_mode='QUATERNION';dp.keyframe_insert(data_path='rotation_quaternion',frame=frame)
  bpy.context.view_layer.update()
scene.frame_set(1)
bpy.ops.object.camera_add(location=(3,-5,2.0))
cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=3;scene.camera=cam
bpy.ops.object.light_add(type='AREA', location=(0,-4,5));bpy.context.object.data.energy=800;bpy.context.object.data.size=5
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.render.resolution_x=400;scene.render.resolution_y=400;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('World');scene.world.color=(.3,.3,.3)
for f in (1,9,17,25):
 scene.frame_set(f); scene.render.filepath=(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_'+('female_' if female else '')+'%02d.png')%f;bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_'+('female' if female else 'a')+'.blend')
