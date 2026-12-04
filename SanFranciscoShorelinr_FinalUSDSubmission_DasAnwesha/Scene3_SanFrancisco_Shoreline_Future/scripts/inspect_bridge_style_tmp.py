import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
root=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
print('root',bool(root),'loaded',root.IsLoaded(),'payload',root.GetMetadata('payload'))
for p in Usd.PrimRange(root):
 if p.IsA(UsdGeom.Mesh):
  mat,_=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial(); print('mesh',p.GetPath(),'material',mat.GetPath() if mat else None)
 if p.IsA(UsdShade.Shader):
  print('shader',p.GetPath(),[(a.GetName(),str(a.Get())) for a in p.GetAttributes() if a.GetName().startswith('inputs:')])
print('bridge motion',root.GetAttribute('xformOp:translate').GetTimeSamples())
