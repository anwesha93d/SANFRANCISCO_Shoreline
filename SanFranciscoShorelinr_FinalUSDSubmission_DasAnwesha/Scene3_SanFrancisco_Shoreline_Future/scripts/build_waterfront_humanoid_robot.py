"""Build a standalone humanoid research-robot concept, with a preview.

Creates a Blender source file, USD asset, and rendered PNG in the supplied
output directory. No existing stage is opened, changed, or animated.
The separately named parts are geometry groups, not a skeletal rig.
Run: blender -b --python build_waterfront_humanoid_robot.py -- OUTPUT_DIR
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color,metallic=0,rough=.35,emission=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=rough
 if emission:p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emission
 return m
ivory=material('Ceramic white armor',(.76,.82,.83),.32,.26)
charcoal=material('Graphite mechanical joints',(.025,.038,.048),.72,.3)
rubber=material('Dark flexible seal',(.012,.02,.027),.15,.48)
silver=material('Brushed metal',(.29,.37,.4),.85,.25)
cyan=material('Cyan status lighting',(.012,.62,.8),.3,.25,1.4)
amber=material('Instrument amber',(.95,.38,.03),.32,.3,.5)
parts=[]
def finish(obj,name,mat):
 obj.name=name;obj.data.materials.append(mat);parts.append(obj)
 if obj.type=='MESH':
  for p in obj.data.polygons:p.use_smooth=True
 return obj
def ellipsoid(name,loc,scale,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=loc);o=bpy.context.object;o.scale=scale;return finish(o,name,mat)
def box(name,loc,scale,mat,bevel=.02):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new('Soft machined edges','BEVEL');mod.width=bevel;mod.segments=3
 o.modifiers.new('Weighted surface normals','WEIGHTED_NORMAL');return finish(o,name,mat)
def link(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);mid=(a+b)/2;obj=ellipsoid(name,mid,(r[0],r[1],(b-a).length/2),mat);obj.rotation_mode='QUATERNION';obj.rotation_quaternion=(b-a).to_track_quat('Z','Y');return obj
def band(name,a,b,r,mat):return link(name,a,b,(r,r),mat)
def plated_link(name,a,b,width,depth,mat):
 a,b=Vector(a),Vector(b);obj=box(name,(a+b)/2,(width,depth,(b-a).length),mat,.018);obj.rotation_mode='QUATERNION';obj.rotation_quaternion=(b-a).to_track_quat('Z','Y');return obj

# Pelvis, waist and independent torso shells.
ellipsoid('Pelvis dark structure',(0,0,1.00),(.16,.10,.13),charcoal)
ellipsoid('Pelvis white shell',(0,-.025,1.02),(.145,.082,.085),ivory)
band('Waist core',(0,0,1.08),(0,0,1.22),.075,rubber)
ellipsoid('Torso central mechanism',(0,.006,1.36),(.17,.09,.22),charcoal)
box('Torso ceramic chest',(0,-.025,1.39),(.31,.16,.34),ivory,.07)
box('Sternum central plate',(0,-.113,1.39),(.16,.018,.23),ivory,.025)
box('Chest sensor bar',(0,-.139,1.43),(.09,.012,.012),cyan,.005)
box('Lower chest identification',(0,-.137,1.305),(.065,.012,.006),silver,.002)
band('Neck actuator',(0,0,1.55),(0,0,1.63),.048,charcoal)
# Head: white shell with a broad black glass visor.
ellipsoid('Head shell',(0,0,1.71),(.09,.075,.115),ivory)
ellipsoid('Face visor',(0,-.061,1.73),(.084,.028,.055),rubber)
box('Optical sensor strip',(0,-.088,1.735),(.115,.008,.008),cyan,.003)
ellipsoid('Rear head module',(0,.074,1.72),(.055,.025,.07),charcoal)
for side,sgn in [('L',-1),('R',1)]:
 hip=(sgn*.105,0,1.0);knee=(sgn*.12,-.006,.60);ankle=(sgn*.13,-.005,.17)
 ellipsoid(side+' hip actuator',hip,(.082,.078,.077),charcoal)
 link(side+' thigh frame',hip,knee,(.069,.064),charcoal)
 plated_link(side+' thigh ceramic armor',(sgn*.11,-.025,.95),(sgn*.12,-.025,.67),.13,.12,ivory)
 ellipsoid(side+' knee joint',knee,(.067,.074,.066),rubber)
 ellipsoid(side+' knee cap',(sgn*.12,-.060,.60),(.059,.033,.062),ivory)
 link(side+' shin frame',knee,ankle,(.048,.049),charcoal)
 plated_link(side+' shin ceramic armor',(sgn*.12,-.02,.54),(sgn*.13,-.02,.23),.105,.10,ivory)
 ellipsoid(side+' ankle actuator',ankle,(.047,.052,.048),charcoal)
 foot=box(side+' foot chassis',(sgn*.13,-.055,.076),(.125,.245,.085),charcoal,.03)
 box(side+' foot armor',(sgn*.13,-.065,.111),(.11,.19,.035),ivory,.015)
 box(side+' foot grip',(sgn*.13,-.065,.032),(.125,.22,.018),rubber,.007)
 shoulder=(sgn*.22,0,1.49);elbow=(sgn*.30,-.012,1.25);wrist=(sgn*.335,-.055,1.06)
 ellipsoid(side+' shoulder actuator',shoulder,(.077,.075,.077),charcoal)
 ellipsoid(side+' shoulder armor',(sgn*.226,-.006,1.495),(.064,.064,.065),ivory)
 link(side+' upper arm frame',shoulder,elbow,(.046,.048),charcoal)
 plated_link(side+' upper arm armor',(sgn*.245,-.01,1.45),(sgn*.29,-.014,1.30),.087,.09,ivory)
 ellipsoid(side+' elbow actuator',elbow,(.047,.052,.047),charcoal)
 link(side+' forearm frame',elbow,wrist,(.035,.04),charcoal)
 plated_link(side+' forearm armor',(sgn*.307,-.025,1.22),(sgn*.329,-.046,1.09),.078,.085,ivory)
 ellipsoid(side+' wrist actuator',wrist,(.033,.035,.032),silver)
 box(side+' palm',(sgn*.338,-.06,1.025),(.075,.032,.072),charcoal,.011)
 for i in range(4):
  x=sgn*.338+(i-1.5)*.015
  link(side+' finger %02d'%i,(x,-.06,.997),(x,-.065,.94),( .006,.007),rubber)
 link(side+' thumb',(sgn*.376,-.062,1.03),(sgn*.39,-.075,.985),(.009,.009),rubber)
 # Narrow illuminated collar on each forearm.
 ellipsoid(side+' forearm status',(sgn*.335,-.096,1.14),(.018,.008,.012),cyan)

# A removable sensor pod identifies the model as a field researcher.
box('Back sensor pack',(0,.091,1.37),(.17,.075,.19),charcoal,.025)
box('Back sensor pack white cap',(0,.135,1.38),(.13,.025,.13),ivory,.015)
ellipsoid('Back telemetry beacon',(0,.15,1.43),(.019,.009,.019),amber)

root=bpy.data.objects.new('Waterfront_Research_Robot',None);bpy.context.collection.objects.link(root)
for obj in parts:obj.parent=root
# Export just the robot; the studio floor and lights are added afterward.
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for obj in parts:obj.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.wm.usd_export(filepath=str(out/'Waterfront_Research_Robot_Concept.usdc'),selected_objects_only=True,export_materials=True)

floor=material('Studio floor',(.09,.12,.15),.18,.52)
base=box('Studio plinth',(0,0,-.065),(1.25,1.25,.08),floor,.04)
def area(name,location,power,size):
 bpy.ops.object.light_add(type='AREA',location=location);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
area('Key', (3,-4,5),500,4);area('Fill',(-3,-2,2.8),260,3);area('Rim',(0,3,3.2),600,2.5)
bpy.ops.object.camera_add(location=(3.1,-5.3,2.65));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=2.35;bpy.context.scene.camera=cam
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=32;sc.render.resolution_x=960;sc.render.resolution_y=960;sc.render.resolution_percentage=100
sc.world.color=(.08,.08,.08);sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/'Waterfront_Research_Robot_Concept.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Waterfront_Research_Robot_Concept.blend'))
bpy.ops.render.render(write_still=True)
print('CREATED standalone robot USD, Blender source and PNG concept preview:',out)
