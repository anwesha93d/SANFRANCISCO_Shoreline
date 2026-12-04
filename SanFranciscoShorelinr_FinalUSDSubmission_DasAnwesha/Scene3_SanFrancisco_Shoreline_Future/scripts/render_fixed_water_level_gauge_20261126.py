"""Blender geometry-only meter check, without RTX water or scene lighting."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdShade
import bpy
from mathutils import Vector
import floating_thermometer_fixed_level_gauge_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/Floating_Rise_Thermometer_20261126'):s.Load(p)
m.apply(s)
def convert(p):return(float(p[0]),-float(p[2]),float(p[1]))
def color(p,t):
 try:
  mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0];sh=mat.ComputeSurfaceSource()[0];c=sh.GetInput('diffuseColor').Get(t);return tuple(c)+(1.,)
 except Exception:return (.33,.37,.38,1.)
def assign(obj,col):
 mat=bpy.data.materials.new('material');mat.diffuse_color=col;obj.data.materials.append(mat)
for t in (0,640,1120):
 bpy.ops.wm.read_factory_settings(use_empty=True);cache=UsdGeom.XformCache(t);inv=cache.GetLocalToWorldTransform(s.GetPrimAtPath(m.METER)).GetInverse()
 def trans(p,v):return convert((cache.GetLocalToWorldTransform(p)*inv).Transform(Gf.Vec3d(*v)))
 def mesh_object(p,pts,faces):
  mesh=bpy.data.meshes.new('geo');mesh.from_pydata([trans(p,v) for v in pts],[],faces);mesh.update();obj=bpy.data.objects.new(p.GetName(),mesh);bpy.context.collection.objects.link(obj);assign(obj,color(p,t))
 for root in (m.METER.GetParentPath(),m.ROOT):
  for p in Usd.PrimRange(s.GetPrimAtPath(root)):
   if UsdGeom.Imageable(p).ComputeVisibility(Usd.TimeCode(t))==UsdGeom.Tokens.invisible:continue
   if p.IsA(UsdGeom.Cube):
    a=(UsdGeom.Cube(p).GetSizeAttr().Get() or 2)/2;pts=[(-a,-a,-a),(a,-a,-a),(a,a,-a),(-a,a,-a),(-a,-a,a),(a,-a,a),(a,a,a),(-a,a,a)];mesh_object(p,pts,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)])
   elif p.IsA(UsdGeom.Sphere):
    r=UsdGeom.Sphere(p).GetRadiusAttr().Get();pts=[];faces=[]
    for i in range(13):
     lat=math.pi*(i/12-.5)
     for j in range(24):
      lon=math.tau*j/24;pts.append((r*math.cos(lat)*math.cos(lon),r*math.sin(lat),r*math.cos(lat)*math.sin(lon)))
    for i in range(12):
     for j in range(24):a=i*24+j;b=i*24+(j+1)%24;faces.append((a,b,b+24,a+24))
    mesh_object(p,pts,faces)
   elif p.IsA(UsdGeom.BasisCurves):
    c=UsdGeom.BasisCurves(p);pts=c.GetPointsAttr().Get(t);counts=c.GetCurveVertexCountsAttr().Get();data=bpy.data.curves.new(p.GetName(),'CURVE');data.dimensions='3D';data.bevel_depth=max(.4,float(c.GetWidthsAttr().Get()[0])/2);idx=0
    for n in counts:
     spline=data.splines.new('POLY');spline.points.add(n-1)
     for j in range(n):spline.points[j].co=(*trans(p,pts[idx+j]),1.)
     idx+=n
    obj=bpy.data.objects.new(p.GetName(),data);bpy.context.collection.objects.link(obj);assign(obj,color(p,t))
 target=Vector((-30,0,170));bpy.ops.object.camera_add(location=(-30,-1000,210));cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=650;cam.data.clip_end=10000
 scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='FLAT';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=1000;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.filepath=str(Path(__file__).parent/('fixed_water_gauge_geometry_%d.png'%t));bpy.ops.render.render(write_still=True);print('RENDER',t,flush=True)
