import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models'); ref.Load()
paths=['/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Waterfront_Reference_Models/Overlook_stone_paving']+['/World/__TierPathLight'+i for i in ('','_01','_02','_03','_04','_05')]
for path in paths:
 p=s.GetPrimAtPath(path)
 if not p: print('MISSING',path);continue
 attr=p.GetAttribute('xformOp:translate')
 print('\n',path,'samples',attr.GetTimeSamples() if attr else None)
 for t in (0,200,382,700):
  cache=UsdGeom.XformCache(Usd.TimeCode(t)); pos=cache.GetLocalToWorldTransform(p).ExtractTranslation()
  bbox=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(p).ComputeAlignedRange()
  print(t,'position',pos,'bbox',bbox.GetMin(),bbox.GetMax())
