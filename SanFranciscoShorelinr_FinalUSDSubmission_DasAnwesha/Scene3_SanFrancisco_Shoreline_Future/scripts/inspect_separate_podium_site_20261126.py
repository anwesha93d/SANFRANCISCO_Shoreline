import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
paths=['/World/Water','/World/Waterfront_Reference_Models','/World/Golden_Gate_Bridge_Connected','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Guided_Floating_Flood_Barrier_20261123']
for path in paths:s.Load(Sdf.Path(path))
cache=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False)
for path in paths:
 p=s.GetPrimAtPath(path)
 if p:
  b=cache.ComputeWorldBound(p).ComputeAlignedRange();print('BOUND',path,b.GetMin(),b.GetMax(),flush=True)
for path in ('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001','/SeaLevelDisplay_Installed','/SeaLevelDisplay_Installed/Body','/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader','/Distant_Shore_Mist_20261124','/Research_Water_Level_Deck_20261124'):
 p=s.GetPrimAtPath(path);print('PRIM',path,bool(p),flush=True)
 if p:
  b=cache.ComputeWorldBound(p).ComputeAlignedRange();print('BOUNDS',b.GetMin(),b.GetMax(),flush=True)
  for a in p.GetAttributes():
   if a.GetName().startswith('xformOp:') or a.GetName()=='info:mdl:sourceAsset':print('ATTR',a.GetName(),a.Get(),list(a.GetTimeSamples())[:10],flush=True)
p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123');c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p);v=c.frustum.ComputeViewMatrix();proj=c.frustum.ComputeProjectionMatrix()
for x in (-2800,-2200,-1700,-1200,-700,500,1000,1600,2400):
 for z in (0,1000,2000,3000,4000,5000,6000):
  q=Gf.Vec4d(x,200,z,1)*v*proj
  if q[3]>0 and -.9<q[0]/q[3]<.9 and -.8<q[1]/q[3]<.8:print('SITE',x,z,'screen',round(q[0]/q[3],3),round(q[1]/q[3],3),flush=True)
