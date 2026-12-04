import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\San_Francisco_Colored_Footprints\San_Francisco_Downtown_Colored.usda'
s=Usd.Stage.Open(path); print('DEFAULT',s.GetDefaultPrim().GetPath(),'UP',UsdGeom.GetStageUpAxis(s),'METERS',UsdGeom.GetStageMetersPerUnit(s),flush=True)
b=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(s.GetDefaultPrim()).ComputeAlignedRange()
print('BOUNDS',b.GetMin(),b.GetMax(), 'SIZE',b.GetSize(),flush=True)
ms=[p for p in s.Traverse() if p.IsA(UsdGeom.Mesh)]; print('MESHES',len(ms),'FACES',sum(len(UsdGeom.Mesh(p).GetFaceVertexCountsAttr().Get()) for p in ms),flush=True)
