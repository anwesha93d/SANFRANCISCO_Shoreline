import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
purposes=[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]
for t in (0,1400,1520):
 for path in ('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement','/World/Water'):
  p=s.GetPrimAtPath(path);b=UsdGeom.BBoxCache(Usd.TimeCode(t),purposes,useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  print(t,path,'min',b.GetMin(),'max',b.GetMax())
