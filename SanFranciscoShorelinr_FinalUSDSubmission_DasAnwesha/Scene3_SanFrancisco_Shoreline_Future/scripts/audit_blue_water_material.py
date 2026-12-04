import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdShade
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path, Usd.Stage.LoadNone)
water=stage.GetPrimAtPath('/World/Water')
print('WATER:',water.GetPath())
print('BOUND:',UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0])
for path in ['/World/Looks/Water_Blue_Ocean_Perlinwaves','/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader','/Environment/Sky','/Environment/DistantLight']:
 p=stage.GetPrimAtPath(path)
 print('\n',path, 'exists',bool(p))
 if p:
  for a in p.GetAttributes():
   n=a.GetName()
   if n.startswith('inputs:') or n.startswith('info:') or n.startswith('outputs:'):
    print(n, 'value',a.Get(), 'times',a.GetTimeSamples(), 'type',a.GetTypeName())
