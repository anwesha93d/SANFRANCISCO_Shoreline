"""Build a separate preview walk on the existing female rig from a local cycle."""
import bpy, math, sys
from mathutils import Vector, Quaternion

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
angle=float(args[0]) if args else 0.0
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
asset=out+r'\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Uniform_F_0001\uniform_f_0001.usd'
clip=r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN_FINAL\Source\FBX\Walks\In_Place\Walk_02_Cheerful_Loop_IP.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=clip)
src=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=True
bpy.ops.wm.usd_import(filepath=asset)
dst=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o!=src)
before=set(bpy.data.objects)
bpy.ops.wm.usd_import(filepath=out+r'\people_assets\uniform_female_base_walk.usdc')
new=set(bpy.data.objects)-before
ref=next(o for o in new if o.type=='ARMATURE')
for o in new: o.hide_render=True
for o in bpy.data.objects:
    if o.type=='MESH' and not o.hide_render:
        mat=bpy.data.materials.new('Preview');mat.diffuse_color=(.65,.65,.65,1);mat.use_nodes=True
        o.data.materials.clear();o.data.materials.append(mat)
if dst.animation_data: dst.animation_data_clear()
mp={'Hip':'pelvis','Waist':'spine_01','Spine01':'spine_02','Spine02':'spine_03','Head':'head',
    'L_Clavicle':'clavicle_l','R_Clavicle':'clavicle_r','L_Upperarm':'upperarm_l','R_Upperarm':'upperarm_r',
    'L_Forearm':'lowerarm_l','R_Forearm':'lowerarm_r','L_Hand':'hand_l','R_Hand':'hand_r',
    'L_Thigh':'thigh_l','R_Thigh':'thigh_r','L_Calf':'calf_l','R_Calf':'calf_r',
    'L_Foot':'foot_l','R_Foot':'foot_r','L_ToeBase':'ball_l','R_ToeBase':'ball_r'}
scene=bpy.context.scene
for frame in range(1,33):
    scene.frame_set(frame)
    ref_rot={bn:ref.pose.bones[bn].rotation_quaternion.copy() for bn in mp}
    arms={bn:ref_rot[bn] for bn in ('L_Clavicle','R_Clavicle','L_Upperarm','R_Upperarm','L_Forearm','R_Forearm','L_Hand','R_Hand')}
    # Uniformly sample the single 36-frame walking cycle, with matched ends.
    src_frame=1+(frame-1)*36/31
    scene.frame_set(int(src_frame),subframe=src_frame-int(src_frame))
    for pb in dst.pose.bones: pb.matrix_basis.identity()
    bpy.context.view_layer.update()
    for bn,source in mp.items():
        if bn in arms: continue
        sp=src.pose.bones[source];dp=dst.pose.bones[bn]
        so=(src.matrix_world @ sp.matrix).to_quaternion();sr=(src.matrix_world @ src.data.bones[source].matrix_local).to_quaternion()
        tr=(dst.matrix_world @ dst.data.bones[bn].matrix_local).to_quaternion()
        align=Quaternion(Vector((0,0,1)),math.radians(angle))
        want=dst.matrix_world.to_quaternion().inverted() @ align @ so @ sr.inverted() @ align.inverted() @ tr
        m=want.to_matrix().to_4x4();m.translation=dp.matrix.translation;dp.matrix=m
        dp.rotation_mode='QUATERNION'
        # Blend in a restrained amount of the distinct cycle, retaining the
        # known stable base pose and avoiding the source's exaggerated stride.
        dp.rotation_quaternion=ref_rot[bn].slerp(dp.rotation_quaternion, .22)
        dp.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        bpy.context.view_layer.update()
    for bn,rotation in arms.items():
        dp=dst.pose.bones[bn];dp.rotation_mode='QUATERNION';dp.rotation_quaternion=rotation;dp.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    bpy.context.view_layer.update()
scene.frame_set(1)
bpy.ops.object.camera_add(location=(3,-5,2.0))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=3;scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=400;scene.render.resolution_y=400;scene.render.resolution_percentage=100
for f in (1,9,17,25):
    scene.frame_set(f);scene.render.filepath=out+('\\uniform_female_distinct_%d_%02d.png'%(angle,f));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out+('\\uniform_female_distinct_%d.blend'%angle))

# Measure the actual modified female pose; preserve this beside the clip.
import json
ground=[]
for frame in range(1,33):
    scene.frame_set(frame); dg=bpy.context.evaluated_depsgraph_get(); lows=[]
    for obj in (o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render):
        ev=obj.evaluated_get(dg); mesh=ev.to_mesh()
        if mesh.vertices: lows.append(min((ev.matrix_world @ v.co).z for v in mesh.vertices))
        ev.to_mesh_clear()
    ground.append(min(lows)*100)
with open(out+r'\people_assets\ground_uniform_female.json','w',encoding='utf8') as f:json.dump(ground,f)
bpy.ops.object.select_all(action='DESELECT')
orig=bpy.data.objects['World']
def pick(obj):
    obj.select_set(True)
    for child in obj.children:pick(child)
pick(orig)
scene.frame_start=1;scene.frame_end=32;scene.render.fps=30
path=out+r'\people_assets\uniform_female_walk.usdc'
bpy.ops.wm.usd_export(filepath=path,selected_objects_only=True,export_animation=True,export_materials=True,export_armatures=True,export_textures_mode='NEW',relative_paths=True,root_prim_path='/Character')
print('UNIFORM_FEMALE_DISTINCT_DONE',path,'ground',min(ground),max(ground))

