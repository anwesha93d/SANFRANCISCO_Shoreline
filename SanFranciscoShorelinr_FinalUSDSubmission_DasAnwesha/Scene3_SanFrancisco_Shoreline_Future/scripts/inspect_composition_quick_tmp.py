import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
s.Load('/World/Golden_Gate_Bridge_Connected')
s.Load('/World/Waterfront_Reference_Models')
for path in ['/SeaLevelDisplay_Installed','/SeaLevelDisplay_Installed/Body','/World/Golden_Gate_Bridge_Connected','/World/Golden_Gate_Bridge_Connected/road','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/SanFrancisco_City_Backdrop','/Environment']:
 p=s.GetPrimAtPath(path)
 if not p: print(path,'MISSING'); continue
 print(path, 'xform',UsdGeom.XformCache(0).GetLocalToWorldTransform(p).ExtractTranslation())
 b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if not b.IsEmpty(): print('bounds', tuple(b.GetMin()), tuple(b.GetMax()))
 if UsdGeom.Xformable(p): print('ops', [(str(o.GetOpName()),str(o.Get(0))) for o in UsdGeom.Xformable(p).GetOrderedXformOps()])
for p in s.Traverse():
 if p.IsA(UsdGeom.Camera): print('CAMERA',p.GetPath())
br=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
for p in br.GetChildren(): print('BRIDGE CHILD',p.GetPath(),p.GetTypeName())
steel=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected/steel')
if steel:
 pts=UsdGeom.Mesh(steel).GetPointsAttr().Get()
 print('STEEL LOCAL BOUNDS',*[ (min(float(p[i]) for p in pts),max(float(p[i]) for p in pts)) for i in range(3)])
 for x in [-640,640]:
  sub=[p for p in pts if abs(p[0]-x)<50 and p[2]>80]
  if sub: print('TOWER LOCAL',x, len(sub),*[ (min(float(p[i]) for p in sub),max(float(p[i]) for p in sub)) for i in range(3)])
