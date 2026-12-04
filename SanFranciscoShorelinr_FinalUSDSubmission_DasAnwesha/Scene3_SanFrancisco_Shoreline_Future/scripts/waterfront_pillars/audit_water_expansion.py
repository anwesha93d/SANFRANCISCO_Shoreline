import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom

p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
assert s
s.Load('/World/Waterfront_Reference_Models')
print('ROOT',s.GetRootLayer().identifier,'metersPerUnit',UsdGeom.GetStageMetersPerUnit(s),'up',UsdGeom.GetStageUpAxis(s),'fps',s.GetTimeCodesPerSecond())
paths=['/World','/World/Water','/World/Waterfront_Reference_Models','/World/Waterfront_Reference_Models/FIXED_curved_promenade','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/SeaLevelDisplay_Installed']
for path in paths:
 q=s.GetPrimAtPath(path)
 print('\n',path,'exists',bool(q),'type',q.GetTypeName() if q else None)
 if not q: continue
 xf=UsdGeom.Xformable(q)
 if xf:
  print('OPS',[(o.GetOpName(),o.GetAttr().Get(),o.GetAttr().GetTimeSamples()) for o in xf.GetOrderedXformOps()])
 for t in (0,700):
  cache=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False)
  b=cache.ComputeWorldBound(q).ComputeAlignedRange()
  if not b.IsEmpty(): print('FRAME',t,'BOUND',tuple(round(v,2) for v in b.GetMin()),tuple(round(v,2) for v in b.GetMax()))
 if path.endswith('/Water'):
  print('POINTS',q.GetAttribute('points').Get());print('EXTENT',q.GetAttribute('extent').Get())
print('\nCAMERAS')
for p in s.Traverse():
 if p.IsA(UsdGeom.Camera):
  camera=UsdGeom.Camera(p)
  print(p.GetPath(),'focal',camera.GetFocalLengthAttr().Get(),'horizAperture',camera.GetHorizontalApertureAttr().Get(),'transform',UsdGeom.XformCache().GetLocalToWorldTransform(p))
