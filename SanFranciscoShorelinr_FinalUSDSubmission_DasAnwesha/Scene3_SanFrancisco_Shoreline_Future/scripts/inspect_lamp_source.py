import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\lamp_TierPathLight_source.usd'
s=Usd.Stage.Open(p)
print('stage',bool(s),'units',UsdGeom.GetStageMetersPerUnit(s),'up',UsdGeom.GetStageUpAxis(s))
print('ROOT',s.GetRootLayer().ExportToString()[:4000])
c=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
for p in s.Traverse():
 print('prim',p.GetPath(),p.GetTypeName(), 'bounds',c.ComputeWorldBound(p).ComputeAlignedRange())
