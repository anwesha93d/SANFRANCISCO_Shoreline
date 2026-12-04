import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models'); ref.Load()
cache=UsdGeom.XformCache(Usd.TimeCode(0)); m=cache.GetLocalToWorldTransform(ref)
print('REFERENCE MATRIX',m)
for name in ['MOVING_overlook_deck','Overlook_stone_paving','SEPARATE_connection_deck','FIXED_curved_promenade']:
 p=s.GetPrimAtPath(str(ref.GetPath())+'/'+name)
 if not p: continue
 bc=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
 b=bc.ComputeRelativeBound(p,ref).ComputeAlignedRange()
 print('PART',name,'REF LOCAL BOUNDS',b.GetMin(),b.GetMax())
for i in range(6):
 name='AgedCopperPathLight'+('' if i==0 else '_%02d'%i)
 p=s.GetPrimAtPath('/World/'+name)
 if not p: continue
 p.Load()
 wt=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p); w=wt.ExtractTranslation(); lp=m.GetInverse().Transform(w)
 print('LAMP',name,'WORLD',w,'REF',lp,'ORDER',p.GetAttribute('xformOpOrder').Get(),'SAMPLES',p.GetAttribute('xformOp:translate').GetTimeSamples(),'PAYLOAD',p.GetMetadata('payload'))
 print(' ATTRS',[(str(a.GetName()),str(a.Get()),a.GetTimeSamples()) for a in p.GetAttributes() if str(a.GetName()).startswith('xformOp:')])
