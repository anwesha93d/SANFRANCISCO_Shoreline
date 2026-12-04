import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(src,Usd.Stage.LoadNone)
paths=['/World','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/Golden_Gate_Bridge_Connected','/World/Water']
for p in paths:
 try:s.Load(Sdf.Path(p))
 except Exception as e:print('LOAD ERROR',p,e)
for p in s.Traverse():
 if any(k.lower() in p.GetName().lower() for k in ('FREE_Sandy_Rock_Hill','coastal_cliff','City_Backdrop','CityGrounding','CoastalLand','ColoredWaterfront','Moss_Rock_06','Waterfront_Highlight_Camera')):
  try:
   bbox=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
   world=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
   print('\nPATH',p.GetPath(),'type',p.GetTypeName(),'vis',UsdGeom.Imageable(p).ComputeVisibility(0),'origin',tuple(round(x,2) for x in world.ExtractTranslation()))
   if not bbox.IsEmpty():print('BOUNDS min',tuple(round(x,2) for x in bbox.GetMin()),'max',tuple(round(x,2) for x in bbox.GetMax()))
   x=UsdGeom.Xformable(p)
   print('OPS',[(str(op.GetOpName()),str(op.Get())) for op in x.GetOrderedXformOps()] if x else [])
  except Exception as e: print('ERROR',p.GetPath(),str(e))
for path in ['/World/Water','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/Waterfront_Highlight_Camera']:
 p=s.GetPrimAtPath(path)
 if not p: print('MISSING',path);continue
 try:
  b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  print('\nBASE',path,'bounds',tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()))
  x=UsdGeom.Xformable(p); print('OPS',[(str(op.GetOpName()),str(op.Get())) for op in x.GetOrderedXformOps()] if x else [])
 except Exception as e: print('ERROR',path,e)
