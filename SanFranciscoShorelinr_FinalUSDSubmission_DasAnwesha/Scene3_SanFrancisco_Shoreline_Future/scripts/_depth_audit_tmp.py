import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for path in ['/World/FREE_Sandy_Rock_Hill','/World/coastal_cliff_01_4k','/World/Golden_Gate_Bridge_Connected','/World/Water','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/Waterfront_Highlight_Camera']:
 p=s.GetPrimAtPath(path)
 if p and not p.IsLoaded(): p.Load()
for path in ['/World/FREE_Sandy_Rock_Hill','/World/coastal_cliff_01_4k','/World/Golden_Gate_Bridge_Connected','/World/Water','/World/Waterfront_Reference_Models/FIXED_curved_promenade','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/ColoredWaterfront','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityGrounding','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/SanFrancisco_City_Backdrop/ColoredWaterfront/RaisedCoastalBank','/Illustrative_SF_ShoreGround','/Waterfront_Highlight_Camera']:
 p=s.GetPrimAtPath(path)
 if not p: print(path,'MISSING');continue
 vis=UsdGeom.Imageable(p).ComputeVisibility()
 xf=UsdGeom.Xformable(p)
 print('\nPRIM',path,'type',p.GetTypeName(),'visibility',vis,'loaded',p.IsLoaded())
 if xf:
  print('OPS',[(o.GetOpName(),str(o.Get()),o.GetAttr().GetTimeSamples()) for o in xf.GetOrderedXformOps()])
  m=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p)
  print('WORLD',str(m))
 for t in (0,1120):
  b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty(): print('BOUNDS',t,tuple(round(v,2) for v in b.GetMin()),tuple(round(v,2) for v in b.GetMax()))
  else: print('BOUNDS',t,'empty')
