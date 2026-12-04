import bpy, math, random, os
from mathutils import Vector
random.seed(15)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(n,c,metal=0,rough=.55):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
stone=mat('Warm limestone',(0.63,0.57,0.47)); metal=mat('Brushed stainless steel',(.43,.46,.43),.7,.25); dark=mat('Dark structure',(.16,.18,.18),.4); wood=mat('Warm timber',(.36,.18,.08)); green=mat('Coastal foliage',(.19,.30,.075)); grass=mat('Coastal ground',(.24,.30,.12)); rock=mat('Boulders',(.48,.45,.38)); purple=mat('Purple flowers',(.31,.10,.42)); yellow=mat('Orange flowers',(.8,.29,.025)); water=mat('Water guide',(.025,.20,.24),.15,.2); light=mat('Lamp glass',(1,.68,.22))
def cube(n,loc,scale,ma):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(ma);return o
def cyl(n,a,b,r,ma):
 d=Vector(b)-Vector(a);mid=(Vector(a)+Vector(b))/2;bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=d.length,location=mid);o=bpy.context.object;o.name=n;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(ma);return o
def rail(n,a,b):
 for h in (.15,.58,1.02): cyl(n,(a[0],a[1],a[2]+h),(b[0],b[1],b[2]+h),.025,metal)
def uvball(n,loc,s,ma):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=loc);o=bpy.context.object;o.name=n;o.scale=s;o.data.materials.append(ma);return o
# View is across the bay: overlook projects to the left of the shore promenade.
deck=cube('MOVING overlook deck',(0,0,1.35),(12,6,.38),dark)
cube('Overlook stone paving',(0,0,1.57),(11.9,5.9,.08),stone)
for x in [i*.8-5.6 for i in range(15)]: cube('Paver joint',(x,0,1.616),(.016,5.9,.008),dark)
for y in [i*.75-2.25 for i in range(7)]: cube('Paver joint',(0,y,1.617),(11.9,.016,.008),dark)
for x in (-4.2,4.2):
 for y in (-2,2):
  cyl('FIXED steel guide column',(x,y,-2.0),(x,y,1.10),.36,metal)
  cyl('MOVING column sleeve',(x,y,.35),(x,y,1.17),.45,metal)
  cyl('MOVING upper collar',(x,y,.96),(x,y,1.19),.49,dark)
  cyl('MOVING lower collar',(x,y,.33),(x,y,.43),.47,metal)
  for z in (-1.0,-.45,.02): cyl('FIXED column detail ring',(x,y,z),(x,y,z+.06),.38,dark)
for x in (-5,-2.5,0,2.5,5): cube('Under deck crossbeam',(x,0,1.05),(.16,5.5,.20),dark)
for y in (-2.6,2.6): cube('Overlook edge fascia',(0,y,1.31),(11.8,.12,.28),metal)
# Guardrails, with opening at right end for gangway.
for y in (-2.92,2.92):
 for i in range(13):
  x=-5.85+i*.975;cyl('Overlook rail post',(x,y,1.62),(x,y,2.67),.028,metal)
 rail('Overlook rail',(-5.85,y,1.62),(5.85,y,1.62))
for i in range(7):
 y=-2.92+i*.973;cyl('Overlook end post',(-5.85,y,1.62),(-5.85,y,2.67),.028,metal)
rail('Overlook end rail',(-5.85,-2.92,1.62),(-5.85,2.92,1.62))
for y in (-2.92,-1.85,1.85,2.92):cyl('Access edge post',(5.85,y,1.62),(5.85,y,2.67),.028,metal)
for a,b in [(-2.92,-1.85),(1.85,2.92)]:rail('Entry edge',(5.85,a,1.62),(5.85,b,1.62))
for x in (-3.8,2):
 cube('Bench seat',(x,-.45,2.08),(1.8,.52,.12),wood)
 cube('Bench back',(x,-.68,2.43),(1.8,.1,.7),wood)
 for dx in (-.65,.65):cube('Bench leg',(x+dx,-.45,1.85),(.1,.1,.45),metal)
for x,y in [(-4,1.2),(3,1.4)]:
 cube('Planter',(x,y,1.96),(1.35,.8,.65),wood)
 for j in range(15):
  a=random.random()*6.28;rr=random.uniform(.03,.4);cyl('Plant leaves',(x+rr*math.cos(a),y+rr*math.sin(a),2.28),(x+rr*1.5*math.cos(a),y+rr*1.5*math.sin(a),2.7+random.random()*.45),.025,green)
# Lighting is supplied by the user via NVIDIA assets.
# Independent shore path, a smooth S bend along the waterfront.
N=48;verts=[];faces=[]
def center(t):return (9.3+1.0*math.sin(t*math.pi)+2.2*(2*t-1)**2,-13+26*t)
for i in range(N+1):
 t=i/N;x,y=center(t);dx=math.pi*math.cos(t*math.pi)+8.8*(2*t-1);dy=26;length=math.hypot(dx,dy);nx=dy/length;ny=-dx/length
 for side in (-1,1):verts.append((x+side*1.8*nx,y+side*1.8*ny,1.55))
for i in range(N):j=2*i;faces.append((j,j+1,j+3,j+2))
mesh=bpy.data.meshes.new('Curved paving mesh');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('FIXED curved promenade',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(stone)
for i in range(0,N+1,2):
 a=verts[2*i];b=verts[2*i+1];cyl('Promenade paving joint',(a[0],a[1],a[2]+.008),(b[0],b[1],b[2]+.008),.008,dark)
for side in (0,1):
 for i in range(N):
  # opening on bay side at deck access
  if side==0 and 19<=i<=29:continue
  a=verts[2*i+side];b=verts[2*(i+1)+side]
  for h in (.15,.58,1.02):cyl('Curved promenade rail',(a[0],a[1],a[2]+h),(b[0],b[1],b[2]+h),.025,metal)
  if i%3==0:cyl('Promenade post',a,(a[0],a[1],a[2]+1.03),.035,metal)
# One broad separate conceptual gangway; hinge geometry is illustrative.
cube('SEPARATE connection deck',(7.2,0,1.55),(2.8,3.4,.16),stone)
for edge in (-1.64,1.64):
 rail('Connection guardrail',(5.8,edge,1.62),(8.6,edge,1.62))
 for x in (5.83,7.2,8.56):cyl('Connection post',(x,edge,1.62),(x,edge,2.66),.026,metal)
cyl('Concept hinge',(5.8,-1.64,1.46),(5.8,1.64,1.46),.08,metal)
cube('Connection end plate',(8.56,0,1.64),(.10,3.2,.03),metal)
# Original green shore and curved pavement layout.
cube('Shore land base',(17,0,.9),(13,30,1.0),grass)
# Decorative test objects are removed below.
for i in range(45):
 x=random.uniform(11.5,22);y=random.uniform(-14,14)
 uvball('Rock',(x,y,1.45),(random.uniform(.25,.8),random.uniform(.25,.65),random.uniform(.15,.38)),rock)
for i in range(160):
 x=random.uniform(11.5,22);y=random.uniform(-14,14);h=random.uniform(.25,.7)
 cyl('Flower stem',(x,y,1.43),(x,y,1.43+h),.018,green)
 uvball('Flower',(x,y,1.43+h),(.07,.07,.12),purple if i%2 else yellow)
for x,y in [(14,-8),(15,3),(16,10)]:
 cyl('Tree trunk',(x,y,1.4),(x,y,4.6),.17,wood)
 for j in range(7):
  uvball('Tree crown',(x+random.uniform(-.8,.8),y+random.uniform(-.8,.8),4.4+random.uniform(-.2,1.1)),(.8,.8,.65),green)
# Landscape objects will be sourced by the user from NVIDIA Assets.
for obj in list(bpy.data.objects):
 if obj.name.startswith(('Tree trunk','Tree crown','Rock','Flower stem','Flower')):
  bpy.data.objects.remove(obj, do_unlink=True)
# The separate lower walkway was removed from this version.
cube('Water reference',(0,0,-.09),(80,80,.1),water)
# Camera and lighting for validation preview only.
world=bpy.context.scene.world;world.color=(.7,.7,.7)
bpy.ops.object.light_add(type='AREA',location=(3,-12,22));bpy.context.object.data.energy=3500;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=18
bpy.ops.object.camera_add(location=(21,-26,13));cam=bpy.context.object;cam.rotation_euler=(Vector((2,0,1.5))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=38;bpy.context.scene.camera=cam
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'Waterfront_Reference_Preview.png');bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if o.type=='MESH' and o.name!='Water reference':o.select_set(True)
bpy.ops.wm.usd_export(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)),'Waterfront_Reference_Models.usdc'),selected_objects_only=True,export_materials=True)
print('FINISHED',len(bpy.data.objects))
