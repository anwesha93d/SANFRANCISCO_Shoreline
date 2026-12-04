import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
import install_waterfront_pedestrians as m
for sex,file in m.ASSETS.items():
 s=Usd.Stage.Open(str(file))
 for p in s.Traverse():
  if p.IsA(UsdShade.Shader):
   print('\n',sex,p.GetPath())
   for a in p.GetAttributes():
    print(a.GetName(), str(a.Get())[:250], 'connections:', a.GetConnections())
  if p.IsA(UsdGeom.Mesh):
   mesh=UsdGeom.Mesh(p); print('MESH',p.GetPath(),'facecount',len(mesh.GetFaceVertexCountsAttr().Get()), 'subsets', [(str(a.GetPath()),len(a.GetIndicesAttr().Get())) for a in UsdGeom.Subset.GetAllGeomSubsets(UsdGeom.Imageable(p))])
