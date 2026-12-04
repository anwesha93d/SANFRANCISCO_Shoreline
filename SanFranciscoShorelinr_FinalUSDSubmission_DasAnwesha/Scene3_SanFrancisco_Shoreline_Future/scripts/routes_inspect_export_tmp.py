import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,UsdShade
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_export.usdc'
s=Usd.Stage.Open(p); print('START_END',s.GetStartTimeCode(),s.GetEndTimeCode(),'UP',UsdGeom.GetStageUpAxis(s),'SCALE',UsdGeom.GetStageMetersPerUnit(s),'DEFAULT',s.GetDefaultPrim())
for prim in s.Traverse():
 if prim.IsA(UsdSkel.Skeleton) or prim.IsA(UsdSkel.Animation) or prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdShade.Material):
  print('PRIM',prim.GetPath(),prim.GetTypeName())
  if prim.IsA(UsdSkel.Animation):
   for name in ['joints','translations','rotations','scales']:
    a=prim.GetAttribute(name); print(name,len(a.GetTimeSamples()),'value count',len(a.Get(1)) if a and a.Get(1) else -1)
  if prim.IsA(UsdGeom.Mesh):print('  skelrel',prim.GetRelationship('skel:skeleton').GetTargets() if prim.GetRelationship('skel:skeleton') else '', 'mat',UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0])
