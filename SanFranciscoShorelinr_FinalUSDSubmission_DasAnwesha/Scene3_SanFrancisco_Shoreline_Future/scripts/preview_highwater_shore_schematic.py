"""Internal schematic only: existing city land + regraded bank + 2100 water."""
import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.append(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
import bpy
from mathutils import Vector
from pxr import Usd,UsdGeom,Gf
import shoreline_highwater_grounding as fix
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
p=fix.preflight(s);fix.apply(s,p)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
green=mat('Coastal bank',(.24,.36,.20));land=mat('Existing city land',(.30,.33,.25));sea=mat('Water at 2100',(.09,.32,.48));city=mat('City outline schematic',(.33,.39,.42))
def mesh_from_usd(path,name,material):
 p=s.GetPrimAtPath(path);mesh=UsdGeom.Mesh(p);a=mesh.GetPointsAttr().Get();cnt=mesh.GetFaceVertexCountsAttr().Get();idx=mesh.GetFaceVertexIndicesAttr().Get();m=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p)
 vertices=[]
 for q in a:
  v=m.Transform(Gf.Vec3d(q));vertices.append((v[0]/100,v[2]/100,v[1]/100))
 faces=[];i=0
 for c in cnt:faces.append(tuple(idx[i:i+c]));i+=c
 d=bpy.data.meshes.new(name);d.from_pydata(vertices,[],faces);d.update();o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.data.materials.append(material)
mesh_from_usd(str(fix.SLOPE),'Regraded shoreline',green)
mesh_from_usd(str(fix.LAND),'Existing city land',land)
lo,hi=fix._bounds(p['water'],1520)
pts=[(lo[0]/100,lo[2]/100,hi[1]/100),(hi[0]/100,lo[2]/100,hi[1]/100),(hi[0]/100,hi[2]/100,hi[1]/100),(lo[0]/100,hi[2]/100,hi[1]/100)]
d=bpy.data.meshes.new('2100 surface');d.from_pydata(pts,[],[(0,1,2,3)]);d.update();o=bpy.data.objects.new('2100 surface',d);bpy.context.collection.objects.link(o);o.data.materials.append(sea)
# Boxes are only schematic indicators for the city side, not source buildings.
for i,(x,y,h) in enumerate([(-135,-32,10),(-140,-18,15),(-148,-8,13),(-130,3,9),(-155,10,16)]):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,1.55+h/2));o=bpy.context.object;o.name='Schematic city marker';o.scale=(6,6,h);o.data.materials.append(city)
bpy.ops.object.camera_add(location=(-20,95,25));cam=bpy.context.object
cam.rotation_euler=(Vector((-100,-15,2))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=210;cam.data.clip_end=1000
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\Shore_Berm_2100_Schematic.png';bpy.ops.render.render(write_still=True)
