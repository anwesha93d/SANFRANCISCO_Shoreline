import sys, bpy
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import install_guided_flood_barrier_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
folder=Path(__file__).resolve().parent
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123');camera=UsdGeom.Camera(p).GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
class View:pass
v=View();v.view=camera.frustum.ComputeViewMatrix();v.projection=camera.frustum.ComputeProjectionMatrix()
plan=m.preflight(s,v);m.apply(s,plan)
output=folder/'guided_barrier_validation_tmp.usda'
if output.exists():output.unlink()
t=Usd.Stage.CreateNew(str(output));UsdGeom.SetStageUpAxis(t,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(t,.01)
for name,path in (('Water','/World/Water'),('Deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck')):
 src=s.GetPrimAtPath(path);parent=UsdGeom.Xform.Define(t,'/P_'+name);parent.AddTransformOp().Set(UsdGeom.XformCache(0).GetLocalToWorldTransform(src.GetParent()))
 child=UsdGeom.Xform.Define(t,'/P_'+name+'/Asset');child.GetPrim().GetReferences().AddReference(source,path)
assert Sdf.CopySpec(s.GetRootLayer(),m.BARRIER,t.GetRootLayer(),m.BARRIER)
cp=UsdGeom.Camera.Define(t,'/PreviewCamera');cp.SetFromCamera(camera)
t.GetRootLayer().Save()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=str(output),import_visible_only=True,import_cameras=True,import_lights=False)
scene=bpy.context.scene
cams=[obj for obj in scene.objects if obj.type=='CAMERA']
if not cams:raise RuntimeError('Camera was not imported')
scene.camera=cams[0]
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
for frame in (0,1120):
 scene.frame_set(frame);scene.render.filepath=str(folder/('guided_barrier_validation_%d_tmp.png'%frame));bpy.ops.render.render(write_still=True)
 print('RENDER_FRAME',frame,flush=True)
print('DONE APPROXIMATE WORKBENCH RENDER',flush=True)
