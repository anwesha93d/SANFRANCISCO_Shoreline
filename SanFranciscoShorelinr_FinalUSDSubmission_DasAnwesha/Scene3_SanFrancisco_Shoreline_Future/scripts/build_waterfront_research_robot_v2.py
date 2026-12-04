"""Build the revised standalone humanoid robot concept.

Usage: blender -b --python build_waterfront_research_robot_v2.py -- OUTPUT_DIR
Outputs USD, Blender source and a PNG preview. No scene is opened or modified.
Separate named rigid parts are prepared for later rigging; no rig is included.
"""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,c,metal=.0,rough=.35,glow=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if glow:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=glow
 return m
armor=mat('Pearl ceramic shell',(.68,.73,.72),.55,.27);edge=mat('Carbon graphite',(.018,.027,.031),.65,.35);flex=mat('Flexible black seals',(.012,.015,.017),.1,.52);titanium=mat('Brushed titanium',(.23,.28,.29),.83,.26);optic=mat('Dark sensor glass',(.012,.024,.033),.52,.18);cyan=mat('Low-intensity cyan indicator',(.03,.5,.57),.3,.23,1.0);amber=mat('Safety status',(.86,.34,.06),.3,.3,.35)
parts=[]
def finish(o,n,m):
 o.name=n;o.data.materials.append(m);parts.append(o)
 if o.type=='MESH':
  for p in o.data.polygons:p.use_smooth=True
 return o
def bevel(o,width=.008):
 mod=o.modifiers.new('Machined edge radii','BEVEL');mod.width=width;mod.segments=3;o.modifiers.new('Smooth panel normals','WEIGHTED_NORMAL')
def box(n,center,size,m,r=.008):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);bevel(o,r);return finish(o,n,m)
def uv(n,center,size,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=center);o=bpy.context.object;o.scale=size;return finish(o,n,m)
def cylinder(n,center,radius,length,m,axis='X'):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=radius,depth=length,location=center);o=bpy.context.object
 if axis=='X':o.rotation_euler[1]=math.pi/2
 elif axis=='Y':o.rotation_euler[0]=math.pi/2
 bevel(o,.003);return finish(o,n,m)
def profile(n,rings,m,segments=16):
 # Rounded octagonal cross-sections for tailored, tapered armor.
 verts=[]
 for z,rx,ry,cx,cy in rings:
  for i in range(segments):
   a=2*math.pi*i/segments;verts.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
 faces=[tuple(reversed(range(segments))),tuple((len(rings)-1)*segments+i for i in range(segments))]
 for j in range(len(rings)-1):
  for i in range(segments):q=(i+1)%segments;faces.append((j*segments+i,j*segments+q,(j+1)*segments+q,(j+1)*segments+i))
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(n,mesh);bpy.context.collection.objects.link(o);bevel(o,.006);return finish(o,n,m)
def tapered(n,a,b,ra,rb,m):
 a,b=Vector(a),Vector(b);dist=(b-a).length
 o=profile(n,[(0,ra[0],ra[1],0,0),(dist*.12,ra[0],ra[1],0,0),(dist*.88,rb[0],rb[1],0,0),(dist,rb[0]*.92,rb[1]*.92,0,0)],m)
 o.location=a;o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y');return o
def screw(n,pos,rad=.009):return cylinder(n,pos,rad,.005,titanium,'Y')

# The robot faces -Y, with a narrow torso, functional frame and compact head.
profile('Exposed abdomen spine',[(.92,.105,.071,0,0),(1.12,.105,.075,0,0),(1.20,.12,.08,0,0)],flex)
for z in (1.01,1.055,1.10,1.145):box('Abdomen rib %.2f'%z,(0,-.075,z),(.16,.013,.014),titanium,.003)
profile('Torso armor shell',[(1.14,.12,.075,0,0),(1.21,.157,.091,0,0),(1.43,.18,.096,0,0),(1.50,.155,.078,0,0)],armor)
profile('Chest center inset',[(1.27,.063,.006,0,-.095),(1.42,.071,.006,0,-.095),(1.46,.055,.005,0,-.09)],edge)
box('Chest identification strip',(0,-.102,1.39),(.076,.006,.009),cyan,.002)
for s in (-1,1):
 box('Collar vent %s'%s,(s*.115,-.091,1.45),(.046,.008,.012),edge,.003)
 screw('Torso fastener upper %s'%s,(s*.13,-.084,1.405),.006)
profile('Pelvis housing',[(.91,.105,.075,0,0),(.96,.155,.09,0,0),(1.04,.135,.075,0,0)],edge)
profile('Pelvic front plate',[(.93,.09,.01,0,-.083),(1.015,.115,.012,0,-.083)],armor)
cylinder('Neck pivot',(0,0,1.52),.038,.085,titanium,'Z');cylinder('Neck seal',(0,0,1.565),.045,.035,flex,'Z')
profile('Head helmet shell',[(1.59,.055,.053,0,.006),(1.62,.082,.066,0,.005),(1.72,.075,.065,0,.005),(1.76,.052,.046,0,.005)],edge)
profile('Helmet crown trim',[(1.725,.065,.052,0,.004),(1.758,.048,.04,0,.004)],armor)
profile('Full black sensor visor',[(1.63,.065,.008,0,-.064),(1.65,.074,.012,0,-.067),(1.705,.07,.012,0,-.063),(1.72,.055,.008,0,-.055)],optic)
box('Forward sensor band',(0,-.081,1.674),(.104,.006,.007),cyan,.002)
for s in (-1,1):
 side='Left' if s<0 else 'Right'
 cylinder(side+' temple pivot',(s*.078,.004,1.675),.025,.022,edge)
 cylinder(side+' temple cap',(s*.09,.004,1.675),.011,.004,titanium)
 # Slim robot appendages with visibly mechanical, nested pivot discs.
 shoulder=(s*.203,0,1.438);elbow=(s*.267,-.008,1.205);wrist=(s*.285,-.025,1.035)
 cylinder(side+' shoulder rotor',shoulder,.053,.065,edge)
 cylinder(side+' shoulder outer cap',(s*.237,0,1.438),.036,.008,titanium)
 tapered(side+' shoulder casing',(s*.22,0,1.43),(s*.247,-.004,1.31),(.055,.058),(.043,.049),armor)
 tapered(side+' upper arm structure',(s*.235,0,1.39),elbow,(.029,.034),(.029,.031),edge)
 cylinder(side+' elbow bearing',elbow,.036,.067,edge)
 cylinder(side+' elbow cap',(s*.302,-.008,1.205),.023,.006,titanium)
 tapered(side+' forearm chassis',elbow,wrist,(.032,.034),(.024,.027),edge)
 tapered(side+' forearm ceramic shell',(s*.27,-.008,1.18),(s*.282,-.02,1.065),(.043,.046),(.032,.038),armor)
 box(side+' arm indicator',(s*.279,-.062,1.13),(.022,.006,.011),cyan,.003)
 cylinder(side+' wrist actuator',wrist,.026,.044,titanium)
 box(side+' palm',(s*.29,-.025,1.00),(.064,.027,.065),edge,.009)
 for i in range(4):
  x=s*.29+(i-1.5)*.013
  tapered(side+' finger %d'%i,(x,-.025,.98),(x,-.029,.93),(.0055,.006),(.0045,.005),flex)
 tapered(side+' thumb',(s*.326,-.03,1.01),(s*.342,-.04,.965),(.008,.008),(.006,.006),flex)
 hip=(s*.102,0,.95);knee=(s*.105,-.004,.565);ankle=(s*.105,-.005,.17)
 cylinder(side+' hip motor',hip,.06,.073,edge);cylinder(side+' hip cover',(s*.14,0,.95),.037,.007,titanium)
 tapered(side+' thigh structural frame',(s*.102,0,.93),knee,(.048,.052),(.038,.043),edge)
 tapered(side+' thigh armor shell',(s*.102,-.012,.89),(s*.105,-.01,.62),(.065,.064),(.052,.052),armor)
 cylinder(side+' knee actuator',knee,.048,.095,edge);cylinder(side+' knee cap',(s*.154,-.004,.565),.03,.006,titanium)
 tapered(side+' shin mechanical core',knee,ankle,(.035,.038),(.025,.03),edge)
 tapered(side+' shin front armor',(s*.105,-.014,.52),(s*.105,-.014,.22),(.053,.052),(.038,.039),armor)
 cylinder(side+' ankle actuator',ankle,.033,.075,edge);cylinder(side+' ankle cap',(s*.143,-.005,.17),.022,.005,titanium)
 box(side+' foot frame',(s*.105,-.050,.09),(.10,.21,.067),edge,.015)
 box(side+' foot white shell',(s*.105,-.060,.125),(.095,.17,.035),armor,.012)
 box(side+' anti-slip sole',(s*.105,-.055,.052),(.105,.205,.014),flex,.006)
 for off in (-.045,.02):box(side+' toe grip '+str(off),(s*.105,off-.06,.044),(.08,.014,.008),titanium,.002)

# Integrated instrumentation is understated, with a future option for a tool.
box('Rear sensor module',(0,.097,1.33),(.15,.05,.18),edge,.018)
box('Rear protective plate',(0,.125,1.34),(.12,.02,.14),armor,.012)
box('Telemetry indicator',(0,.138,1.385),(.045,.007,.009),amber,.002)
root=bpy.data.objects.new('Waterfront_Research_Robot_V2',None);bpy.context.collection.objects.link(root)
for obj in parts:obj.parent=root
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for obj in parts:obj.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.wm.usd_export(filepath=str(out/'Waterfront_Research_Robot_V2.usdc'),selected_objects_only=True,export_materials=True)
floor=mat('Preview only floor',(.085,.10,.115),.25,.45);box('Preview only plinth',(0,0,0),(1.15,1.15,.08),floor,.02)
def light(n,pos,power,size):
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.name=n;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,.95))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(3,-4,4),450,3.8);light('Fill',(-3,-2,3),240,3);light('Rim',(1,3,3),600,2.7)
bpy.ops.object.camera_add(location=(2.2,-5.8,2.25));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=2.18;bpy.context.scene.camera=cam
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=48;sc.render.resolution_x=1100;sc.render.resolution_y=1100;sc.render.resolution_percentage=100;sc.world.color=(.08,.08,.08);sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/'Waterfront_Research_Robot_V2.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Waterfront_Research_Robot_V2.blend'));bpy.ops.render.render(write_still=True)
print('CREATED revised independent USD, Blender and preview:',out)
