import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path)
for path in ['/World','/World/Water','/World/Golden_Gate_Bridge_Connected']:
 p=s.GetPrimAtPath(path); print('\nPRIM',path,'valid',bool(p))
 if not p: continue
 print('type',p.GetTypeName(),'payload',p.GetMetadata('payload'),'references',p.GetMetadata('references'),'loaded',p.IsLoaded(),'active',p.IsActive())
 if p.IsA(UsdGeom.Xformable):
  xf=UsdGeom.Xformable(p); print('ops',[(str(op.GetOpName()),str(op.GetAttr().Get()),op.GetAttr().GetTimeSamples()) for op in xf.GetOrderedXformOps()])
 for t in (0,660,1400,1520):
  cache=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]);b=cache.ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty(): print('bounds',t,tuple(b.GetMin()),tuple(b.GetMax()))
 print('children',[(c.GetName(),c.GetTypeName()) for c in p.GetChildren()][:80])
print('stage',s.GetStartTimeCode(),s.GetEndTimeCode(),'units',UsdGeom.GetStageMetersPerUnit(s),'up',UsdGeom.GetStageUpAxis(s),'tps',s.GetTimeCodesPerSecond())
