import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
water=stage.GetPrimAtPath('/World/Water')
m=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0]
print('WATER MATERIAL',m.GetPath() if m else None,flush=True)
for p in water.GetProperties():
 if 'primvars' in str(p.GetName()) or 'material' in str(p.GetName()):print(p.GetName(),str(p),flush=True)
