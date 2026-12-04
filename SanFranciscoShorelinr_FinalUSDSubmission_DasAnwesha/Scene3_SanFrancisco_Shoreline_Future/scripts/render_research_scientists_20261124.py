"""Approximate standalone research-deck silhouette for visual QA only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import research_scientists_deck_20261124 as m
import bpy
from mathutils import Vector
workspace=Path(__file__).resolve().parent
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
m.apply(s,m.preflight(s))
# Blender's USD importer renders the bind pose rather than resolving the
# character's UsdSkel animation. Bake a validation-only point override in
# this disposable stage so the Workbench image shows the actual USD pose.
for sex in ('Male','Female'):
 person=s.GetPrimAtPath(m.GROUP.AppendChild('Researcher_'+sex))
 actor=s.GetPrimAtPath(person.GetPath().AppendChild('Character'))
 roots=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)]
 if len(roots)!=1:raise RuntimeError('Cannot find researcher skeleton root')
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate)
 skels=[p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdSkel.Skeleton)]
 meshes=[p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdGeom.Mesh)]
 if len(skels)!=1 or len(meshes)!=1:raise RuntimeError('Unexpected researcher rig or mesh')
 transforms=cache.GetSkelQuery(UsdSkel.Skeleton(skels[0])).ComputeSkinningTransforms(Usd.TimeCode(0))
 query=cache.GetSkinningQuery(meshes[0]);mesh=UsdGeom.Mesh(meshes[0]);pts=mesh.GetPointsAttr().Get()
 if not query.ComputeSkinnedPoints(transforms,pts,Usd.TimeCode(0)):raise RuntimeError('Could not resolve researcher posed vertices')
 mesh.GetPointsAttr().Set(pts)
 print('POSE VALIDATION',sex,len(pts),flush=True)
out=workspace/'research_deck_preview_20261124_tmp.usda'
if out.exists():out.unlink()
layer=Sdf.Layer.CreateNew(str(out));Sdf.CopySpec(s.GetRootLayer(),m.GROUP,layer,m.GROUP)
# The temporary USD is outside the target scene's directory: resolve each
# copied researcher reference against its packaged model for this render.
for sex in ('male','female'):
 path=m.GROUP.AppendChild('Researcher_'+sex.title()).AppendChild('Character')
 spec=layer.GetPrimAtPath(path)
 if not spec:raise RuntimeError('Missing copied researcher actor')
 spec.referenceList.prependedItems=[Sdf.Reference(str(m.ASSETS[sex]).replace('\\','/'))]
temp=Usd.Stage.Open(layer);UsdGeom.SetStageUpAxis(temp,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(temp,.01);temp.SetDefaultPrim(temp.GetPrimAtPath(m.GROUP));layer.Save()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=str(out),import_visible_only=True,import_cameras=False,import_lights=False)
objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];print('IMPORTED',len(objects),flush=True)
if len(objects)<15:raise RuntimeError('Could not import research deck geometry')
for o in objects:
 if 'Cesar' in o.name or 'Olivia' in o.name:print('CHARACTER',o.name,tuple(round(v,2) for v in o.dimensions),flush=True)
pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)));center=(lo+hi)/2;size=hi-lo
print('BOUND',tuple(lo),tuple(hi),flush=True)
bpy.ops.object.camera_add(location=(center.x+size.x*1.8,center.y-size.y*.3,center.z+size.z*.85));cam=bpy.context.object
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=max(size.x,size.y,size.z)*1.5;cam.data.clip_end=1e7
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1300;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.filepath=str(workspace/'research_scientists_preview_20261124.png');bpy.ops.render.render(write_still=True)
print('PASS RESEARCH DECK APPROXIMATE RENDER',flush=True)
