import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,Sdf
import preview_research_thermometer_20261124 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
folder=Path(__file__).resolve().parent
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
deck=UsdGeom.Xform.Define(s,m.DECK);op=deck.AddTranslateOp();op.Set(Gf.Vec3d(850,151.1,1820))
for t,r in zip(m.TIMES,m.RISES):op.Set(Gf.Vec3d(850,151.1+r,1820),Usd.TimeCode(t))
floor=UsdGeom.Cube.Define(s,m.DECK.AppendChild('TestFloor'));floor.CreateSizeAttr(1);floor.AddTranslateOp().Set(Gf.Vec3d(0,-12,0));floor.AddScaleOp().Set(Gf.Vec3f(500,24,500))
plan=m.preflight(s);m.apply(s,plan)
camera_prim=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123');camera=UsdGeom.Camera(camera_prim).GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(camera_prim)
v=camera.frustum.ComputeViewMatrix();p=camera.frustum.ComputeProjectionMatrix()
for name in ('MainPanel','Title','Baseline','TickLabel_150'):
    b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(m.METER.AppendChild(name))).ComputeAlignedRange();lo,hi=b.GetMin(),b.GetMax();pts=[]
    for x in (lo[0],hi[0]):
     for y in (lo[1],hi[1]):
      for z in (lo[2],hi[2]):
       q=Gf.Vec4d(x,y,z,1)*v*p;pts.append((q[0]/q[3],q[1]/q[3]))
    print('PROJECT',name,'x',min(x[0] for x in pts),max(x[0] for x in pts),'y',min(x[1] for x in pts),max(x[1] for x in pts),flush=True)
out=folder/'research_thermometer_validation_tmp.usda'
if out.exists():out.unlink()
t=Usd.Stage.CreateNew(str(out));UsdGeom.SetStageUpAxis(t,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(t,.01)
Sdf.CopySpec(s.GetRootLayer(),m.DECK,t.GetRootLayer(),m.DECK)
cp=UsdGeom.Camera.Define(t,'/PreviewCamera');cp.SetFromCamera(camera);t.GetRootLayer().Save()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=str(out),import_visible_only=True,import_cameras=True,import_lights=False)
scene=bpy.context.scene;cams=[o for o in scene.objects if o.type=='CAMERA'];assert cams;scene.camera=cams[0]
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.frame_set(1120);scene.render.filepath=str(folder/'research_thermometer_validation_1120_tmp.png');bpy.ops.render.render(write_still=True)
print('DONE approximate camera-angle thermometer render',flush=True)
