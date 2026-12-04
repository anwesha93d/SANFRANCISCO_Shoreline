"""Approximate geometry-only preview; does not modify the original scene."""
import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import install_guided_flood_barrier_20261123 as base
import preview_upright_guided_barrier_20261123 as upright
import realistic_barrier_overflow_20261123 as effect
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
folder=Path(__file__).resolve().parent;s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
base.apply(s,base.preflight(s));upright.apply(s,upright.preflight(s));effect.apply(s,effect.preflight(s))
camera_prim=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123');camera=UsdGeom.Camera(camera_prim).GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(camera_prim)
output=folder/'upright_barrier_render_temp.usda'
if output.exists():output.unlink()
t=Usd.Stage.CreateNew(str(output));UsdGeom.SetStageUpAxis(t,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(t,.01)
for name,path in (('Water','/World/Water'),('Deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck')):
 src=s.GetPrimAtPath(path);parent=UsdGeom.Xform.Define(t,'/P_'+name);parent.AddTransformOp().Set(UsdGeom.XformCache(0).GetLocalToWorldTransform(src.GetParent()))
 child=UsdGeom.Xform.Define(t,'/P_'+name+'/Asset');child.GetPrim().GetReferences().AddReference(source,path)
assert Sdf.CopySpec(s.GetRootLayer(),base.BARRIER,t.GetRootLayer(),base.BARRIER)
v=UsdGeom.Imageable(t.GetPrimAtPath(effect.FX)).GetVisibilityAttr()
for frame in v.GetTimeSamples():v.ClearAtTime(Usd.TimeCode(frame))
v.Set(UsdGeom.Tokens.inherited)
cp=UsdGeom.Camera.Define(t,'/PreviewCamera');cp.SetFromCamera(camera);t.GetRootLayer().Save()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=str(output),import_visible_only=False,import_cameras=True,import_lights=False)
scene=bpy.context.scene;scene.camera=next(obj for obj in scene.objects if obj.type=='CAMERA')
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
effects=[o for o in scene.objects if any(n in o.name for n in ('SurfaceFlow','WaterlineFoam','DownstreamSheet'))]
for frame in (0,1240):
 scene.frame_set(frame)
 for o in effects:o.hide_render=(frame==0)
 scene.render.filepath=str(folder/('upright_barrier_geometry_%d_tmp.png'%frame));bpy.ops.render.render(write_still=True)
print('PASS geometry preview only, ocean material appearance not reproduced',flush=True)
