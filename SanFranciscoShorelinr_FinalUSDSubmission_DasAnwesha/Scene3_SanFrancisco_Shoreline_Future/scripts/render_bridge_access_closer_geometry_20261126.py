"""Blender workbench layout check; water, materials and light are approximations."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdShade
import bpy
from mathutils import Vector
import bridge_monitoring_access_response_20261126 as m
import bring_bridge_access_display_closer_20261126 as refine
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift'):s.Load(p)
if not s.GetPrimAtPath(m.ROOT):m.apply(s)
refine.apply(s)
def convert(v):return(float(v[0]),-float(v[2]),float(v[1]))
def color(p,t):
 if p.GetPath()==m.WATER:return (.15,.23,.31,1)
 if p.GetPath()==m.BRIDGE.AppendChild('steel'):return (.65,.19,.08,1)
 if p.GetPath()==m.BRIDGE.AppendChild('road'):return (.22,.24,.25,1)
 try:
  material=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0];sh=material.ComputeSurfaceSource()[0];return tuple(sh.GetInput('diffuseColor').Get(t))+(1.,)
 except Exception:return (.32,.34,.35,1)
def attach(obj,col):
 mat=bpy.data.materials.new('preview');mat.diffuse_color=col;obj.data.materials.append(mat)
for t in (0,1000):
 bpy.ops.wm.read_factory_settings(use_empty=True);cache=UsdGeom.XformCache(t)
 def trans(p,v):return convert(cache.GetLocalToWorldTransform(p).Transform(Gf.Vec3d(*v)))
 def mesh_obj(p,pts,faces):
  mesh=bpy.data.meshes.new('geom');mesh.from_pydata([trans(p,v) for v in pts],[],faces);mesh.update();obj=bpy.data.objects.new(p.GetName(),mesh);bpy.context.collection.objects.link(obj);attach(obj,color(p,t))
 for path in (m.WATER,m.BRIDGE,m.ROOT):
  for p in Usd.PrimRange(s.GetPrimAtPath(path)):
   if UsdGeom.Imageable(p).ComputeVisibility(t)==UsdGeom.Tokens.invisible:continue
   if p.IsA(UsdGeom.Mesh):
    g=UsdGeom.Mesh(p);pts=g.GetPointsAttr().Get(t);counts=g.GetFaceVertexCountsAttr().Get(t);indices=g.GetFaceVertexIndicesAttr().Get(t)
    if not pts or not counts or not indices:continue
    faces=[];offset=0
    for n in counts:faces.append(tuple(indices[offset:offset+n]));offset+=n
    mesh_obj(p,pts,faces)
   elif p.IsA(UsdGeom.Cube):
    a=(UsdGeom.Cube(p).GetSizeAttr().Get() or 2)/2;pts=[(-a,-a,-a),(a,-a,-a),(a,a,-a),(-a,a,-a),(-a,-a,a),(a,-a,a),(a,a,a),(-a,a,a)];mesh_obj(p,pts,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)])
   elif p.IsA(UsdGeom.Sphere):
    r=UsdGeom.Sphere(p).GetRadiusAttr().Get();pts=[];faces=[]
    for i in range(9):
     lat=math.pi*(i/8-.5)
     for j in range(16):a=math.tau*j/16;pts.append((r*math.cos(lat)*math.cos(a),r*math.sin(lat),r*math.cos(lat)*math.sin(a)))
    for i in range(8):
     for j in range(16):a=i*16+j;b=i*16+(j+1)%16;faces.append((a,b,b+16,a+16))
    mesh_obj(p,pts,faces)
   elif p.IsA(UsdGeom.BasisCurves):
    g=UsdGeom.BasisCurves(p);pts=g.GetPointsAttr().Get(t);counts=g.GetCurveVertexCountsAttr().Get();data=bpy.data.curves.new('lines','CURVE');data.dimensions='3D';data.bevel_depth=max(.4,float(g.GetWidthsAttr().Get()[0])/2);idx=0
    for n in counts:
     spline=data.splines.new('POLY');spline.points.add(n-1)
     for j in range(n):spline.points[j].co=(*trans(p,pts[idx+j]),1.)
     idx+=n
    obj=bpy.data.objects.new(p.GetName(),data);bpy.context.collection.objects.link(obj);attach(obj,color(p,t))
 cm=cache.GetLocalToWorldTransform(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123'));eye=Vector(convert(cm.ExtractTranslation()));forward=Vector(convert(cm.TransformDir(Gf.Vec3d(0,0,-1))));bpy.ops.object.camera_add(location=eye);cam=bpy.context.object;cam.rotation_euler=forward.to_track_quat('-Z','Y').to_euler();cam.data.lens=32.;cam.data.sensor_width=36.;cam.data.clip_end=100000
 scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='FLAT';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.filepath=str(Path(__file__).parent/('bridge_access_closer_geometry_%d.png'%t));bpy.ops.render.render(write_still=True);print('RENDER',t,flush=True)

