"""Workbench pose inspection; colors are placeholders, not the Composer render."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdSkel
import bpy
from mathutils import Vector
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as third
import lab_conversation_hologram_20261126 as m
import refine_researcher_hand_movements_20261126 as refine
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
if not s.GetPrimAtPath(third.MARK):third.apply(s)
if not s.GetPrimAtPath(m.MARK):m.apply(s)
refine.apply(s)
def convert(p):return (float(p[0]),-float(p[2]),float(p[1]))
def assign(obj,col):
 mat=bpy.data.materials.new('display');mat.diffuse_color=(*col,1);obj.data.materials.append(mat)
def addcube(prim,cache,inv):
 g=UsdGeom.Cube(prim);size=g.GetSizeAttr().Get() or 2.;h=size/2.;matrix=cache.GetLocalToWorldTransform(prim)*inv
 pts=[convert(matrix.Transform(Gf.Vec3d(x,y,z))) for x,y,z in ((-h,-h,-h),(h,-h,-h),(h,h,-h),(-h,h,-h),(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h))]
 mesh=bpy.data.meshes.new('box');mesh.from_pydata(pts,[],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)]);mesh.update();obj=bpy.data.objects.new(prim.GetName(),mesh);bpy.context.collection.objects.link(obj);assign(obj,(.25,.31,.34))
for frame in (100,150,300,470,540,610):
 bpy.ops.wm.read_factory_settings(use_empty=True);cache=UsdGeom.XformCache(frame);inv=cache.GetLocalToWorldTransform(s.GetPrimAtPath(m.P)).GetInverse()
 for path in (m.P.AppendChild('Deck'),m.P.AppendChild('ResearchStation')):
  for p in Usd.PrimRange(s.GetPrimAtPath(path)):
   if p.IsA(UsdGeom.Cube) and UsdGeom.Imageable(p).ComputeVisibility()!=UsdGeom.Tokens.invisible:addcube(p,cache,inv)
 for sex in ('Male','Female'):
  person=s.GetPrimAtPath(m.P.AppendChild('Researcher_'+sex));root=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));meshprim=next(x for x in Usd.PrimRange(root) if x.IsA(UsdGeom.Mesh));skcache=UsdSkel.Cache();skcache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=skcache.GetSkelQuery(UsdSkel.Skeleton(skel));query=skcache.GetSkinningQuery(meshprim);geom=UsdGeom.Mesh(meshprim);points=geom.GetPointsAttr().Get();assert query.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(frame),points,frame);matrix=cache.GetLocalToWorldTransform(meshprim)*inv
  points=[convert(matrix.Transform(Gf.Vec3d(*p))) for p in points];counts=geom.GetFaceVertexCountsAttr().Get();indices=geom.GetFaceVertexIndicesAttr().Get();off=0;faces=[]
  for n in counts:faces.append(tuple(indices[off:off+n]));off+=n
  mesh=bpy.data.meshes.new(sex);mesh.from_pydata(points,[],faces);mesh.update();obj=bpy.data.objects.new(sex,mesh);bpy.context.collection.objects.link(obj);assign(obj,(.75,.61,.47) if sex=='Male' else (.5,.70,.75))
 target=Vector((-35,-95,110));bpy.ops.object.camera_add(location=(850,-170,300));cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=500;cam.data.clip_end=10000
 scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=1000;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.render.filepath=str(Path(__file__).parent/('refined_hands_geometry_%d.png'%frame));bpy.ops.render.render(write_still=True);print('QA_RENDER',frame,flush=True)

