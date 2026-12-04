"""Render temporary research-podium geometry for pose QA in Blender."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import preview_cloud_research_floatmeter_20261126 as previous
import waterfront_natural_motion_working_20261126 as motion
import bpy
from mathutils import Vector
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
previous.apply(s,previous.preflight(s));motion.apply(s);dm=previous._load('research_scientists_deck_safe_surface_20261124')
for frame in (0,60):
 for sex in ('Male','Female'):
  person=s.GetPrimAtPath(motion.PODIUM.AppendChild('Researcher_'+sex));actor=person.GetChild('Character')
  root=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)][0]
  skel=[p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton)][0]
  mesh=[p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Mesh)][0]
  cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate)
  transforms=cache.GetSkelQuery(UsdSkel.Skeleton(skel)).ComputeSkinningTransforms(Usd.TimeCode(frame))
  query=cache.GetSkinningQuery(mesh);geo=UsdGeom.Mesh(mesh);points=geo.GetPointsAttr().Get(Usd.TimeCode.Default())
  if not query.ComputeSkinnedPoints(transforms,points,Usd.TimeCode(frame)):raise RuntimeError('Could not compute skinning.')
  geo.GetPointsAttr().Set(points,Usd.TimeCode(frame))
 tmp=Path(__file__).resolve().parent/('research_pose_natural_%d_tmp.usda'%frame)
 if tmp.exists():tmp.unlink()
 layer=Sdf.Layer.CreateNew(str(tmp));Sdf.CopySpec(s.GetRootLayer(),motion.PODIUM,layer,motion.PODIUM)
 for sex in ('male','female'):
  spec=layer.GetPrimAtPath(motion.PODIUM.AppendPath('Researcher_'+sex.title()+'/Character'))
  spec.referenceList.prependedItems=[Sdf.Reference(str(dm.ASSETS[sex]).replace('\\','/'))]
 t=Usd.Stage.Open(layer);UsdGeom.SetStageUpAxis(t,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(t,.01);t.SetDefaultPrim(t.GetPrimAtPath(motion.PODIUM))
 t.SetStartTimeCode(frame);t.SetEndTimeCode(frame);layer.Save()
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=str(tmp),import_visible_only=True,import_cameras=False,import_lights=False)
 bpy.context.scene.frame_set(frame)
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
 lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)));center=(lo+hi)/2;size=hi-lo
 bpy.ops.object.camera_add(location=(center.x+size.x*1.5,center.y-size.y*1.2,center.z+size.z*.8));cam=bpy.context.object
 cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=max(size.x,size.y,size.z)*1.5;cam.data.clip_end=1e7
 scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
 scene.render.resolution_x=1100;scene.render.resolution_y=800;scene.render.resolution_percentage=100
 scene.render.filepath=str(Path(__file__).resolve().parent/('research_pose_natural_%d.png'%frame));bpy.ops.render.render(write_still=True)
 print('RESEARCH_QA_IMAGE',frame,flush=True)

