import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models'); ref.Load()
for t in (0,700):
 c=UsdGeom.XformCache(t); m=c.GetLocalToWorldTransform(ref); inv=m.GetInverse()
 print('FRAME',t,'REF MATRIX',m)
 for path in ['/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Waterfront_Reference_Models/SEPARATE_connection_deck','/World/Waterfront_Reference_Models/FIXED_curved_promenade']:
  p=s.GetPrimAtPath(path); b=UsdGeom.BBoxCache(t,[UsdGeom.Tokens.default_,UsdGeom.Tokens.proxy,UsdGeom.Tokens.render]); box=b.ComputeWorldBound(p).ComputeAlignedRange(); rb=b.ComputeRelativeBound(p,ref).ComputeAlignedRange(); print('BOUND',path,'world',box,'ref',rb)
 for i in range(6):
  path='/World/AgedCopperPathLight'+('' if i==0 else '_%02d'%i); p=s.GetPrimAtPath(path)
  if not p: continue
  world=c.GetLocalToWorldTransform(p).ExtractTranslation(); rel=inv.Transform(world); tr=p.GetAttribute('xformOp:translate'); print('LAMP',i,'world',world,'ref_local',rel,'tr',tr.Get(t),'samples',tr.GetTimeSamples(),'meta',p.GetMetadata('payload'))
