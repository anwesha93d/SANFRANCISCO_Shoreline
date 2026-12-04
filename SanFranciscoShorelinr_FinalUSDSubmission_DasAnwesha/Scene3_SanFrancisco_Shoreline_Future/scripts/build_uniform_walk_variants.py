"""Retarget an existing local walk to two added NVIDIA characters in Blender."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector,Quaternion

female = '--female' in sys.argv
sex = 'female' if female else 'male'
root=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
charroot=root/'people_assets'/'nvidia_characters'/'Assets'/'Characters'/'Reallusion'/'ActorCore'
model=charroot/('Uniform_F_0001' if female else 'Uniform_M_0001')/('uniform_f_0001.usd' if female else 'uniform_m_0001.usd')
clip=Path(r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN\Animations\Walking_WithInPlace.fbx')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=str(model))
target=next(o for o in bpy.data.objects if o.type=='ARMATURE')
orig=bpy.data.objects['World']
character_meshes=[o for o in bpy.data.objects if o.type=='MESH']
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(clip))
new=set(bpy.data.objects)-before
source=next(o for o in new if o.type=='ARMATURE')
for o in new:o.hide_render=True
if target.animation_data:target.animation_data_clear()
mapping={'Hip':'Hips','Waist':'Spine','Spine01':'Spine1','Spine02':'Spine2','Head':'Head',
 'L_Clavicle':'LeftShoulder','L_Upperarm':'LeftArm','L_Forearm':'LeftForeArm','L_Hand':'LeftHand',
 'R_Clavicle':'RightShoulder','R_Upperarm':'RightArm','R_Forearm':'RightForeArm','R_Hand':'RightHand',
 'L_Thigh':'LeftUpLeg','L_Calf':'LeftLeg','L_Foot':'LeftFoot','L_ToeBase':'LeftToeBase',
 'R_Thigh':'RightUpLeg','R_Calf':'RightLeg','R_Foot':'RightFoot','R_ToeBase':'RightToeBase'}
for t,s in mapping.items():assert target.pose.bones.get(t) and source.pose.bones.get('mixamorig:'+s),(t,s)
for frame in range(1,33):
 bpy.context.scene.frame_set(frame)
 for t,s in mapping.items():
  tb=target.pose.bones[t];sb=source.pose.bones['mixamorig:'+s]
  wt=(target.matrix_world.to_quaternion() @ tb.bone.matrix_local.to_quaternion()).normalized()
  ws=(source.matrix_world.to_quaternion() @ sb.bone.matrix_local.to_quaternion()).normalized()
  align=wt.inverted() @ Quaternion((0,0,1),math.pi/2) @ ws
  tb.rotation_mode='QUATERNION';tb.rotation_quaternion=align @ sb.matrix_basis.to_quaternion() @ align.inverted()
  tb.keyframe_insert(data_path='rotation_quaternion',frame=frame)
scene=bpy.context.scene
ground=[]
for frame in range(1,33):
 scene.frame_set(frame); deps=bpy.context.evaluated_depsgraph_get();lo=[]
 for obj in character_meshes:
  ev=obj.evaluated_get(deps); mesh=ev.to_mesh()
  if mesh.vertices:lo.append(min((ev.matrix_world @ v.co).z for v in mesh.vertices))
  ev.to_mesh_clear()
 ground.append(min(lo)*100)
with (root/'people_assets'/('ground_uniform_'+sex+'.json')).open('w',encoding='utf8') as f:json.dump(ground,f)
scene.frame_set(1);deps=bpy.context.evaluated_depsgraph_get();coords=[]
for p in character_meshes:
 e=p.evaluated_get(deps);coords.extend(e.matrix_world @ Vector(c) for c in e.bound_box)
center=Vector(tuple((min(v[i] for v in coords)+max(v[i] for v in coords))*.5 for i in range(3)))
bpy.ops.object.camera_add(location=center+Vector((0,-6,0)))
cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=2.6
scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=400;scene.render.resolution_y=400;scene.render.resolution_percentage=100
for frame in (1,16):
 scene.frame_set(frame);scene.render.filepath=str(root/('uniform_'+sex+'_preview_%02d.png'%frame));bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
def pick(o):
 o.select_set(True)
 for c in o.children:pick(c)
pick(orig)
scene.frame_start=1;scene.frame_end=32;scene.render.fps=30
out=root/'people_assets'/('uniform_'+sex+'_walk.usdc')
bpy.ops.wm.usd_export(filepath=str(out),selected_objects_only=True,export_animation=True,export_materials=True,export_armatures=True,export_textures_mode='NEW',relative_paths=True,root_prim_path='/Character')
print('DONE',sex,'clip',out,'ground',min(ground),max(ground))
