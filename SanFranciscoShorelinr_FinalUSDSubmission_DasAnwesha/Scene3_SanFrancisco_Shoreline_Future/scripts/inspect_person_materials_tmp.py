import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,UsdUtils,Sdf
import install_waterfront_pedestrians as m
for sex,p in m.ASSETS.items():
 s=Usd.Stage.Open(str(p));print(sex,'units',UsdGeom.GetStageUpAxis(s),UsdGeom.GetStageMetersPerUnit(s))
 for prim in s.Traverse():
  if prim.IsA(UsdGeom.Mesh):
   mat=UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
   print('mesh',prim.GetPath(),'bound',mat.GetPath() if mat else 'NONE')
 layers,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(p)))
 print('DEPENDENCIES',len(layers),len(assets),'unresolved',unresolved)
