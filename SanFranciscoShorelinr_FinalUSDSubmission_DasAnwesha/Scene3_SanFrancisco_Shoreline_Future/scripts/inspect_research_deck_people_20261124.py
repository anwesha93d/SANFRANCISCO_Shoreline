import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,UsdSkel,UsdUtils,Sdf
import install_waterfront_pedestrians as m
for sex,p in m.ASSETS.items():
 s=Usd.Stage.Open(str(p));print('ASSET',sex,str(p),'UP',UsdGeom.GetStageUpAxis(s),'METERS',UsdGeom.GetStageMetersPerUnit(s),flush=True)
 for prim in s.Traverse():
  if prim.IsA(UsdGeom.Mesh):
   mat=UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
   print('MESH',str(prim.GetPath()),'MATERIAL',str(mat.GetPath()) if mat else 'NONE',flush=True)
 print('DEPENDENCIES',UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(p)))[2],flush=True)
 print('CLIP',m._clip(sex)[1].GetPath(),flush=True)
print('PASS CHARACTER ASSET INVENTORY',flush=True)
