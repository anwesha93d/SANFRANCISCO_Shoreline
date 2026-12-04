import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf
f=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(f,Usd.Stage.LoadAll)
r=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
for n in ['MOVING_overlook_deck','FIXED_curved_promenade','SEPARATE_connection_deck','Overlook_stone_paving']:
 p=s.GetPrimAtPath(r.GetPath().AppendChild(n));
 if p:
  c=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]); w=c.ComputeWorldBound(p).ComputeAlignedRange(); b=c.ComputeRelativeBound(p,r).ComputeAlignedRange()
  print('PART',n,'ref bounds',b,'world bounds',w)
for suf in ('','_01','_02','_03','_04','_05'):
 p=s.GetPrimAtPath('/World/AgedCopperPathLight'+suf)
 if not p: continue
 print('\nLAMP',p.GetPath(),'payload',p.GetMetadata('payload'),'ref',p.GetMetadata('references'))
 for t in (0,200,483,700):
  cache=UsdGeom.XformCache(Usd.TimeCode(t)); m=cache.GetLocalToWorldTransform(p); rm=cache.GetLocalToWorldTransform(r); pos=m.ExtractTranslation(); local=rm.GetInverse().Transform(pos)
  print('time',t,'world',pos,'ref',local)
 print('ops',[(str(op.GetOpName()),str(op.Get()),op.GetAttr().GetTimeSamples()) for op in UsdGeom.Xformable(p).GetOrderedXformOps()])
