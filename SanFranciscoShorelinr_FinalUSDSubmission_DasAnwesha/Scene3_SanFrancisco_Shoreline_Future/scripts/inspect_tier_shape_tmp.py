import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
paths=[r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\3-TierPathLight.usd',r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\geometry_3-TierPathLight.usd']
for path in paths:
 s=Usd.Stage.Open(path,Usd.Stage.LoadAll); print('FILE',path,'UP',UsdGeom.GetStageUpAxis(s),'UNITS',UsdGeom.GetStageMetersPerUnit(s))
 for p in s.Traverse():
  if p.GetTypeName() in ('Mesh','Xform'):
   b=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
   print('PRIM',p.GetPath(),'TYPE',p.GetTypeName(),'bounds',b,'ops',[(str(o.GetOpName()),str(o.Get())) for o in UsdGeom.Xformable(p).GetOrderedXformOps()])
