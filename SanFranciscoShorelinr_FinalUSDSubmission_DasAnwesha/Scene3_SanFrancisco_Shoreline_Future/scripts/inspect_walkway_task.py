import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
p = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_Telescoping.usdc'
s=Usd.Stage.Open(p)
print('up axis',UsdGeom.GetStageUpAxis(s),'scale',UsdGeom.GetStageMetersPerUnit(s),'default',s.GetDefaultPrim().GetPath())
for x in s.GetDefaultPrim().GetChildren():
 n=x.GetName()
 if any(t in n.lower() for t in ['connection','hinge','overlook_deck']):
  xf=UsdGeom.Xformable(x)
  cache=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default','render','proxy'])
  bb=cache.ComputeWorldBound(x).ComputeAlignedRange()
  print('PRIM',x.GetPath(),x.GetTypeName(),'OPS', [(str(o.GetOpName()),str(o.Get())) for o in xf.GetOrderedXformOps()],'BBOX',bb)
