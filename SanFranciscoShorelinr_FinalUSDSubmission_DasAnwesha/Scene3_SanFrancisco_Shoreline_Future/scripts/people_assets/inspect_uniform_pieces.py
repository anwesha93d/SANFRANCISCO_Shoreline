import os, sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, UsdSkel, UsdShade
base=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore'
for folder,file in [('Uniform_F_0001','uniform_f_0001.usd'),('Uniform_M_0001','uniform_m_0001.usd')]:
 stage=Usd.Stage.Open(os.path.join(base,folder,file))
 print('\n',folder)
 for prim in stage.Traverse():
  if prim.IsA(UsdGeom.Mesh):
   mesh=UsdGeom.Mesh(prim); pts=mesh.GetPointsAttr().Get()
   if not pts: continue
   pmin=[min(p[i] for p in pts) for i in range(3)];pmax=[max(p[i] for p in pts) for i in range(3)]
   mat,_=UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()
   print(prim.GetName(),'points',len(pts),'bounds',pmin,pmax,'material',mat.GetPath() if mat else None)
