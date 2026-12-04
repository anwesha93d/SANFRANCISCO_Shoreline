import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for path in ('/Environment/Sky','/Environment/DistantLight','/World/Waterfront_Reference_Models/env_light'):
 prim=s.GetPrimAtPath(path);print(path, bool(prim),prim.GetTypeName() if prim else '')
 if prim:
  for name in ('inputs:texture:file','inputs:exposure','inputs:intensity','visibility','userProperties:waterfrontDaylight20261122'):
   a=prim.GetAttribute(name)
   if a: print(name,repr(a.Get()),a.GetTimeSamples())
print('timeline',s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
