"""Approximate workbench preview of discussion and walking positions."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdSkel
import bpy
from mathutils import Vector
import separate_waterfront_discussion_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in (m.ROOT,m.WALKERS,'/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed'):s.Load(p)
m.apply(s)
def convert(v):return(float(v[0]),-float(v[2]),float(v[1]))
def assign(obj,c):
 mat=bpy.data.materials.new('mat');mat.diffuse_color=(*c,1);obj.data.materials.append(mat)
for t in (0,320,640):
 bpy.ops.wm.read_factory_settings(use_empty=True);cache=UsdGeom.XformCache(t)
 def trans(p,v):return convert(cache.GetLocalToWorldTransform(p).Transform(Gf.Vec3d(*v)))
 def geo(p,points,faces,c):
  mesh=bpy.data.meshes.new('mesh');mesh.from_pydata([trans(p,v) for v in points],[],faces);mesh.update();o=bpy.data.objects.new(p.GetName(),mesh);bpy.context.collection.objects.link(o);assign(o,c)
 for path in (m.DECK,'/World/Waterfront_Reference_Models/Bench_back','/World/Waterfront_Reference_Models/Bench_seat','/SeaLevelDisplay_Installed/Body','/SeaLevelDisplay_Installed/Face'):
  root=s.GetPrimAtPath(path)
  for p in Usd.PrimRange(root):
   if UsdGeom.Imageable(p).ComputeVisibility(t)==UsdGeom.Tokens.invisible:continue
   c=(.025,.06,.09) if 'SeaLevelDisplay' in str(p.GetPath()) else ((.54,.32,.13) if 'Bench' in str(p.GetPath()) else (.42,.46,.48))
   if p.IsA(UsdGeom.Mesh):
    g=UsdGeom.Mesh(p);pts=g.GetPointsAttr().Get(t);counts=g.GetFaceVertexCountsAttr().Get(t);idx=g.GetFaceVertexIndicesAttr().Get(t)
    if pts is None or counts is None or idx is None:continue
    f=[];j=0
    for n in counts:f.append(tuple(idx[j:j+n]));j+=n
    geo(p,pts,f,c)
   elif p.IsA(UsdGeom.Cube):
    a=(UsdGeom.Cube(p).GetSizeAttr().Get() or 2)/2;geo(p,[(-a,-a,-a),(a,-a,-a),(a,a,-a),(-a,a,-a),(-a,-a,a),(a,-a,a),(a,a,a),(-a,a,a)],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)],c)
 roots=[m.ROOT.AppendChild('Observer_Male'),m.ROOT.AppendChild('Observer_Female'),m.WALKERS.AppendChild('Person_03_male'),m.WALKERS.AppendChild('Person_05_female')]
 for index,path in enumerate(roots):
  actor=s.GetPrimAtPath(path)
  for root in (p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)):
   if UsdGeom.Imageable(root).ComputeVisibility(t)==UsdGeom.Tokens.invisible:continue
   skels=[p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton)]
   if not skels:continue
   skcache=UsdSkel.Cache();skcache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=skcache.GetSkelQuery(UsdSkel.Skeleton(skels[0]))
   if not sq:continue
   for p in (v for v in Usd.PrimRange(root) if v.IsA(UsdGeom.Mesh)):
    if UsdGeom.Imageable(p).ComputeVisibility(t)==UsdGeom.Tokens.invisible:continue
    g=UsdGeom.Mesh(p);pts=g.GetPointsAttr().Get();query=skcache.GetSkinningQuery(p)
    if not query or not query.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),pts,t):continue
    counts=g.GetFaceVertexCountsAttr().Get();idx=g.GetFaceVertexIndicesAttr().Get();faces=[];j=0
    for n in counts:faces.append(tuple(idx[j:j+n]));j+=n
    geo(p,pts,faces,[(.9,.55,.3),(.55,.75,.8),(.85,.33,.15),(.1,.65,.57)][index])
 target=Vector((0,-2500,250));bpy.ops.object.camera_add(location=(3500,-2500,480));cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=1350;cam.data.clip_end=10000
 sc=bpy.context.scene;sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100;sc.render.filepath=str(Path(__file__).parent/('discussion_separation_geometry_%d.png'%t));bpy.ops.render.render(write_still=True);print('RENDER',t,flush=True)
