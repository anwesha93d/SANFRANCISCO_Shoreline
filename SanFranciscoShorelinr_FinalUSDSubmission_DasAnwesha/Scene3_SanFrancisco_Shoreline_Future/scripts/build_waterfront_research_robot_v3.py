"""Build an independent reference-inspired humanoid robot concept.

Usage: blender -b --python build_waterfront_research_robot_v3.py -- OUTPUT_DIR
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
armor=mat('Satin white precision shell',(.78,.81,.79),.34,.30);edge=mat('Carbon graphite',(.018,.027,.031),.65,.35);flex=mat('Flexible black seals',(.012,.015,.017),.1,.52);titanium=mat('Brushed titanium',(.23,.28,.29),.83,.26);optic=mat('Dark sensor glass',(.012,.024,.033),.52,.18);cyan=mat('Low-intensity cyan indicator',(.03,.5,.57),.3,.23,.7);amber=mat('Safety status',(.86,.34,.06),.3,.3,.35)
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
profile('Exposed abdomen spine',[(.92,.065,.06,0,0),(1.08,.067,.065,0,0),(1.20,.09,.071,0,0)],flex)
for z in (1.005,1.035,1.065):box('Abdomen rib %.3f'%z,(0,-.063,z),(.09,.009,.007),titanium,.002)
profile('Torso armor shell',[(1.08,.09,.065,0,0),(1.15,.113,.079,0,0),(1.24,.132,.088,0,0),(1.43,.155,.088,0,0),(1.50,.14,.072,0,0)],armor)
profile('Subtle chest center panel',[(1.18,.073,.004,0,-.081),(1.39,.095,.004,0,-.089),(1.46,.09,.004,0,-.078)],armor)
box('Chest service marking',(0,-.096,1.40),(.024,.003,.004),titanium,.001)
for s in (-1,1):
 box('Collar vent %s'%s,(s*.103,-.081,1.45),(.026,.005,.006),edge,.002)
 screw('Torso fastener upper %s'%s,(s*.10,-.09,1.405),.004)
profile('Pelvis housing',[(.90,.07,.055,0,0),(.96,.12,.075,0,0),(1.02,.105,.065,0,0)],edge)
profile('Pelvic front plate',[(.91,.055,.009,0,-.065),(.98,.077,.01,0,-.071)],edge)
cylinder('Neck pivot',(0,0,1.52),.038,.085,titanium,'Z');cylinder('Neck seal',(0,0,1.565),.045,.035,flex,'Z')
profile('Head helmet shell',[(1.59,.038,.042,0,.006),(1.62,.061,.057,0,.005),(1.70,.067,.059,0,.005),(1.745,.047,.046,0,.005)],edge)
profile('Helmet crown trim',[(1.708,.055,.052,0,.004),(1.741,.042,.038,0,.004)],edge)
profile('Full black sensor visor',[(1.635,.047,.006,0,-.052),(1.65,.058,.01,0,-.055),(1.695,.052,.01,0,-.052),(1.71,.04,.006,0,-.048)],optic)
box('Forward sensor band',(0,-.068,1.68),(.074,.004,.004),cyan,.001)
for s in (-1,1):
 side='Left' if s<0 else 'Right'
 cylinder(side+' temple pivot',(s*.064,.004,1.67),.018,.014,edge)
 cylinder(side+' temple cap',(s*.073,.004,1.67),.009,.004,titanium)
 # Slim robot appendages with visibly mechanical, nested pivot discs.
 shoulder=(s*.17,0,1.432);elbow=(s*.235,-.008,1.205);wrist=(s*.27,-.045,1.025)
 cylinder(side+' shoulder rotor',shoulder,.044,.05,edge)
 cylinder(side+' shoulder outer cap',(s*.197,0,1.432),.028,.008,titanium)
 tapered(side+' shoulder casing',(s*.176,-.002,1.47),(s*.203,-.004,1.365),(.052,.052),(.043,.046),armor)
 tapered(side+' upper arm armor',(s*.198,-.006,1.355),(s*.228,-.007,1.24),(.04,.043),(.032,.034),armor)
 tapered(side+' upper arm structure',(s*.205,0,1.39),elbow,(.025,.029),(.025,.027),edge)
 cylinder(side+' elbow bearing',elbow,.031,.058,edge)
 cylinder(side+' elbow cap',(s*.265,-.008,1.205),.02,.006,titanium)
 tapered(side+' forearm chassis',elbow,wrist,(.032,.034),(.024,.027),edge)
 tapered(side+' forearm ceramic shell',(s*.239,-.012,1.18),(s*.265,-.038,1.055),(.037,.04),(.028,.032),armor)
 box(side+' arm indicator',(s*.25,-.055,1.13),(.012,.004,.007),titanium,.002)
 cylinder(side+' wrist actuator',wrist,.026,.044,titanium)
 box(side+' palm',(s*.275,-.048,.99),(.057,.027,.066),edge,.008)
 for i in range(4):
  x=s*.275+(i-1.5)*.011
  tapered(side+' finger %d'%i,(x,-.048,.967),(x,-.052,.918),(.0055,.006),(.0045,.005),flex)
 tapered(side+' thumb',(s*.304,-.052,1.0),(s*.323,-.06,.955),(.008,.008),(.006,.006),flex)
 hip=(s*.095,0,.945);knee=(s*.135,-.055,.565);ankle=(s*.17,.025,.19)
 cylinder(side+' hip motor',hip,.06,.073,edge);cylinder(side+' hip cover',(s*.14,0,.95),.037,.007,titanium)
 tapered(side+' thigh structural frame',(s*.095,0,.93),knee,(.037,.043),(.034,.038),edge)
 tapered(side+' thigh armor shell',(s*.098,-.008,.89),(s*.13,-.047,.62),(.051,.057),(.043,.046),armor)
 cylinder(side+' knee actuator',knee,.042,.08,edge);cylinder(side+' knee cap',(s*.177,-.055,.565),.027,.006,titanium)
 uv(side+' white front knee shield',(s*.135,-.093,.565),(.037,.018,.043),armor)
 tapered(side+' shin mechanical core',knee,ankle,(.035,.038),(.025,.03),edge)
 tapered(side+' shin front armor',(s*.14,-.05,.52),(s*.167,.018,.235),(.046,.047),(.033,.033),armor)
 cylinder(side+' ankle actuator',ankle,.031,.068,edge);cylinder(side+' ankle cap',(s*.206,.025,.19),.02,.005,titanium)
 box(side+' foot frame',(s*.17,-.025,.105),(.09,.20,.055),edge,.012)
 box(side+' foot white shell',(s*.17,-.03,.137),(.085,.16,.027),armor,.01)
 # Reference-inspired removable roller assemblies, shown as design details.
 box(side+' skate rail',(s*.17,-.025,.067),(.055,.19,.012),titanium,.004)
 box(side+' skate side spar',(s*.205,-.025,.060),(.008,.20,.014),titanium,.003)
 for i,off in enumerate((-.10,-.05,0.,.05)):
  cylinder(side+' roller %d'%i,(s*.17,off-.015,.043),.022,.065,flex)
  cylinder(side+' roller hub %d'%i,(s*.205,off-.015,.043),.009,.004,titanium)

# Integrated instrumentation is understated, with a future option for a tool.
box('Rear sensor module',(0,.097,1.33),(.15,.05,.18),edge,.018)
box('Rear protective plate',(0,.125,1.34),(.12,.02,.14),armor,.012)
box('Telemetry indicator',(0,.138,1.385),(.045,.007,.009),amber,.002)
root=bpy.data.objects.new('Waterfront_Research_Robot_V3',None);bpy.context.collection.objects.link(root)
for obj in parts:obj.parent=root
bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
for obj in parts:obj.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.wm.usd_export(filepath=str(out/'Waterfront_Research_Robot_V3.usdc'),selected_objects_only=True,export_materials=True)
floor=mat('Preview only floor',(.085,.10,.115),.25,.45);box('Preview only plinth',(0,0,-.019),(1.15,1.15,.08),floor,.02)
def light(n,pos,power,size):
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.name=n;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,.95))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(3,-4,4),450,3.8);light('Fill',(-3,-2,3),240,3);light('Rim',(1,3,3),600,2.7)
bpy.ops.object.camera_add(location=(2.2,-5.8,2.25));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=2.18;bpy.context.scene.camera=cam
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=64;sc.render.resolution_x=1100;sc.render.resolution_y=1100;sc.render.resolution_percentage=100;sc.world.color=(.08,.08,.08);sc.view_settings.view_transform='AgX';sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/'Waterfront_Research_Robot_V3.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Waterfront_Research_Robot_V3.blend'));bpy.ops.render.render(write_still=True)
print('CREATED revised independent USD, Blender and preview:',out)
