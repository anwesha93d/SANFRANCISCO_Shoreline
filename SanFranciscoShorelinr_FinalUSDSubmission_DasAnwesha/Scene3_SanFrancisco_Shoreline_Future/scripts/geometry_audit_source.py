import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\geometry_3-TierPathLight.usd'
s=Usd.Stage.Open(p);print('STAGE',bool(s),'default',s.GetDefaultPrim().GetPath(), 'up', UsdGeom.GetStageUpAxis(s), 'units',UsdGeom.GetStageMetersPerUnit(s)); print(s.GetRootLayer().ExportToString()[:20000])
for x in s.Traverse():
 if x.IsA(UsdGeom.Gprim):
  r=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(x).ComputeAlignedRange()
  print(x.GetPath(),x.GetTypeName(),'bounds',r.GetMin(),r.GetMax())
