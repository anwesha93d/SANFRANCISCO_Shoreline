import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\San_Francisco_Colored_Footprints\San_Francisco_Downtown_Colored.usda'
s = Usd.Stage.Open(path)
root = s.GetDefaultPrim()
print('DEFAULT', root.GetPath(), 'UNITS', UsdGeom.GetStageMetersPerUnit(s), 'UP', UsdGeom.GetStageUpAxis(s))
r = UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(root).ComputeAlignedRange()
print('MIN',r.GetMin(),'MAX',r.GetMax(),'SIZE',r.GetSize())
meshes = [p for p in s.Traverse() if p.IsA(UsdGeom.Mesh)]
print('MESHES',len(meshes),'POINTS',sum(len(UsdGeom.Mesh(p).GetPointsAttr().Get() or []) for p in meshes))
print('FACES',sum(len(UsdGeom.Mesh(p).GetFaceVertexCountsAttr().Get() or []) for p in meshes))
