import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd'
s=Usd.Stage.Open(path)
for p in s.Traverse():
 if p.IsA(UsdGeom.Mesh):
  m=UsdGeom.Mesh(p); print('MESH',p.GetPath(),'faces',len(m.GetFaceVertexCountsAttr().Get()),'points',len(m.GetPointsAttr().Get()))
  for q in UsdGeom.PrimvarsAPI(p).GetPrimvars():
   if 'st' in q.GetPrimvarName(): print('UV',q.GetPrimvarName(),'interpolation',q.GetInterpolation(),'len',len(q.Get()),'indexed',q.IsIndexed(),'indices',len(q.GetIndices()) if q.IsIndexed() else None)
  mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0];print('material',mat.GetPath() if mat else None)
  print('children',[(str(x.GetPath()),x.GetTypeName()) for x in p.GetChildren()])
