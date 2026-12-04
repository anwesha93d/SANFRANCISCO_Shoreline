import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_Telescoping.usdc'
s=Usd.Stage.Open(p)
b=UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
for x in s.GetPrimAtPath('/root').GetChildren():
    if any(x.GetName().startswith(n) for n in ('Bench','Planter','Plant_leaves')):
        print(str(x.GetPath()),'world',b.ComputeWorldBound(x).ComputeAlignedRange(),'local',b.ComputeLocalBound(x).ComputeAlignedRange(),'ops',[(str(o.GetOpName()),o.Get()) for o in UsdGeom.Xformable(x).GetOrderedXformOps()])
        for c in x.GetChildren():
            mat,_=UsdShade.MaterialBindingAPI(c).ComputeBoundMaterial()
            print(' child',c.GetName(), c.GetTypeName(),'mat',str(mat.GetPath()) if mat else None)
