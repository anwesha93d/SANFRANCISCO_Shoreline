import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
print('timeline',s.GetEndTimeCode(),'ref transform',UsdGeom.XformCache(0).GetLocalToWorldTransform(ref))
for x in ref.GetChildren():
 n=x.GetName()
 if n in ('SEPARATE_connection_deck','MOVING_overlook_deck','FIXED_curved_promenade','FIXED_shore_landing','Connection_landing'):
  print('\nPRIM',str(x.GetPath()), 'visible',UsdGeom.Imageable(x).ComputeVisibility())
  for t in (0,700,1120,1240):
   b=UsdGeom.BBoxCache(t,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(x).ComputeAlignedRange()
   br=UsdGeom.BBoxCache(t,['default','render','proxy'],useExtentsHint=False).ComputeRelativeBound(x,ref).ComputeAlignedRange()
   print('t',t,'world',tuple(b.GetMin()),tuple(b.GetMax()),'local',tuple(br.GetMin()),tuple(br.GetMax()))
  print('ops',[(str(op.GetOpName()),op.GetAttr().GetTimeSamples()) for op in UsdGeom.Xformable(x).GetOrderedXformOps()])
