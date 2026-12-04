"""Approximate geometry-only check; does not render RTX, fog, or human rigs."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade
import future_research_lab_open_scene_20261126 as m
import research_lab_holograms_connector_20261126 as enhancement
import refine_lab_hologram_flash_20261126 as fix
import bpy
from mathutils import Vector
scene_path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(scene_path,Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(Sdf.Path(p))
if not s.GetPrimAtPath(m.LAB):m.apply(s)
if not s.GetPrimAtPath(enhancement.HOLO):enhancement.build(s)
fix.apply(s);cache=UsdGeom.XformCache(0);root=cache.GetLocalToWorldTransform(s.GetPrimAtPath(m.PODIUM));root_inv=root.GetInverse()
bpy.ops.wm.read_factory_settings(use_empty=True)
def convert(p):return (float(p[0]),-float(p[2]),float(p[1]))
def color(prim):
 try:
  mat=UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
  shader=mat.ComputeSurfaceSource()[0] if mat else None
  val=shader.GetInput('diffuseColor').Get() if shader and shader.GetInput('diffuseColor') else None
  return tuple(val)+(1.,) if val is not None else (.36,.39,.40,1.)
 except Exception:return (.36,.39,.40,1.)
def assign(obj,rgba):
 mat=bpy.data.materials.new('mat');mat.diffuse_color=rgba;obj.data.materials.append(mat)
def transform(prim,xyz):return convert((cache.GetLocalToWorldTransform(prim)*root_inv).Transform(Gf.Vec3d(*xyz)))
def cube(prim):
 size=UsdGeom.Cube(prim).GetSizeAttr().Get() or 2.;a=size/2.
 points=[transform(prim,(x,y,z)) for x,y,z in ((-a,-a,-a),(a,-a,-a),(a,a,-a),(-a,a,-a),(-a,-a,a),(a,-a,a),(a,a,a),(-a,a,a))]
 mesh=bpy.data.meshes.new('cube');mesh.from_pydata(points,[],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(4,0,3,7)]);mesh.update()
 obj=bpy.data.objects.new(prim.GetName(),mesh);bpy.context.collection.objects.link(obj);assign(obj,color(prim))
def curves(prim):
 geom=UsdGeom.BasisCurves(prim);points=geom.GetPointsAttr().Get();counts=geom.GetCurveVertexCountsAttr().Get();data=bpy.data.curves.new(prim.GetName(),'CURVE');data.dimensions='3D';data.bevel_depth=max(.4,float(geom.GetWidthsAttr().Get()[0])/2);data.bevel_resolution=1
 idx=0
 for n in counts:
  line=data.splines.new('POLY');line.points.add(n-1)
  for j in range(n):line.points[j].co=(*transform(prim,points[idx+j]),1.)
  idx+=n
 obj=bpy.data.objects.new(prim.GetName(),data);bpy.context.collection.objects.link(obj);assign(obj,color(prim))
for path in (m.PODIUM.AppendChild('Deck'),m.PODIUM.AppendChild('ResearchStation'),m.LAB,enhancement.HOLO):
 for prim in Usd.PrimRange(s.GetPrimAtPath(path)):
  if UsdGeom.Imageable(prim).ComputeVisibility()==UsdGeom.Tokens.invisible:continue
  if prim.IsA(UsdGeom.Cube):cube(prim)
  elif prim.IsA(UsdGeom.BasisCurves):curves(prim)
# Simple markers show where the two people stand; these are not their rigs.
for name in ('Male','Female'):
 p=s.GetPrimAtPath(m.PODIUM.AppendChild('Researcher_'+name));v=(cache.GetLocalToWorldTransform(p)*root_inv).ExtractTranslation();bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=20,depth=150,location=(v[0],-v[2],75));assign(bpy.context.object,(.55,.55,.57,1.))
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=14,location=(v[0],-v[2],162));assign(bpy.context.object,(.66,.60,.54,1.))
target=Vector((0,0,110));bpy.ops.object.camera_add(location=(1350,-170,440));cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=760;cam.data.clip_end=10000
sc=bpy.context.scene;sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='FLAT';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_shadows=False;sc.render.resolution_x=1200;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.render.filepath=str(Path(__file__).resolve().parent/'refine_lab_hologram_flash_geometry_20261126.png');bpy.ops.render.render(write_still=True)
print('GEOMETRY_QA_RENDER_COMPLETE',flush=True)


