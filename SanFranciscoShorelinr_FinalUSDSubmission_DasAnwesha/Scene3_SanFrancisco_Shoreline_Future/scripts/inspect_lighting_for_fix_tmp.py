import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdLux, UsdGeom
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p)
print('time',s.GetStartTimeCode(),s.GetEndTimeCode(),'up',UsdGeom.GetStageUpAxis(s))
for pr in s.Traverse():
 if pr.HasAPI(UsdLux.LightAPI) or pr.GetTypeName().endswith('Light'):
  print('LIGHT',str(pr.GetPath()),pr.GetTypeName(),'visible',UsdGeom.Imageable(pr).ComputeVisibility(0))
  for a in pr.GetAttributes():
   if a.GetName().startswith(('inputs:','xformOp:')):
    v=a.Get()
    if v is not None: print(' ',a.GetName(),str(v))
