import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
paths=['/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/ColoredWaterfront','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityGrounding','/World/FREE_Sandy_Rock_Hill','/World/coastal_cliff_01_4k','/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/Waterfront_Highlight_Camera']
for path in paths:
 p=s.GetPrimAtPath(path)
 if not p: print(path,'MISSING');continue
 p.Load()
 print('\n',path,p.GetTypeName(),'vis',UsdGeom.Imageable(p).ComputeVisibility(0))
 x=UsdGeom.Xformable(p)
 if x:print('ops',[(str(o.GetOpName()),str(o.Get()),o.GetAttr().GetTimeSamples()) for o in x.GetOrderedXformOps()])
 box=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if not box.IsEmpty():print('bounds',tuple(round(a,2) for a in box.GetMin()),tuple(round(a,2) for a in box.GetMax()))
 print('transform',UsdGeom.XformCache(0).GetLocalToWorldTransform(p))
