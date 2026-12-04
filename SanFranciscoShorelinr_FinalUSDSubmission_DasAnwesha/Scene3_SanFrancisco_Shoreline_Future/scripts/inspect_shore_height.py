import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path)
print('stage end',s.GetEndTimeCode())
purposes=[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]
for path in ['/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/CityAsset','/SanFrancisco_City_Backdrop/ColoredWaterfront','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement','/World/Water']:
 p=s.GetPrimAtPath(path);print('PRIM',path,bool(p))
 if not p: continue
 print('visible',UsdGeom.Imageable(p).ComputeVisibility(0),'ops',[(str(o.GetOpName()),str(o.Get(0))) for o in UsdGeom.Xformable(p).GetOrderedXformOps()])
 for t in [0,1400,1520]:
  b=UsdGeom.BBoxCache(Usd.TimeCode(t),purposes,useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  print('bounds',t,'empty',b.IsEmpty(),'min',b.GetMin(),'max',b.GetMax())
