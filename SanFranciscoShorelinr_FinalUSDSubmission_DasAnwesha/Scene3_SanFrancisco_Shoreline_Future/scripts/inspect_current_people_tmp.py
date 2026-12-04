import sys, os
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, UsdSkel, Sdf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/Waterfront_Pedestrian_Preview'))
g=s.GetPrimAtPath('/Waterfront_Pedestrian_Preview')
print('group',bool(g),'children', [str(p.GetPath()) for p in g.GetChildren()] if g else None)
if g:
 for p in g.GetChildren():
  print('PATH',p.GetPath(),'xformops',[(str(op.GetOpName()), len(op.GetAttr().GetTimeSamples())) for op in UsdGeom.Xformable(p).GetOrderedXformOps()])
  actor=s.GetPrimAtPath(p.GetPath().AppendChild('Character'))
  print('actor',bool(actor),'reference',str(actor.GetMetadata('references')) if actor else None)
  for q in Usd.PrimRange(p):
   if q.IsA(UsdSkel.Animation):print('anim',q.GetPath(),len(q.GetAttribute('joints').Get()),[(a,len(q.GetAttribute(a).GetTimeSamples())) for a in ('rotations','translations','scales')])
   elif q.IsA(UsdSkel.Skeleton):print('skeleton',q.GetPath(),len(q.GetAttribute('joints').Get()),str(UsdSkel.BindingAPI(q).GetAnimationSourceRel().GetTargets()))
