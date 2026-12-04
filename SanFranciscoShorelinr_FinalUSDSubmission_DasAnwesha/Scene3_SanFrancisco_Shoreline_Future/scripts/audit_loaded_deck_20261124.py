import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
path=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck');stage.Load(path)
p=stage.GetPrimAtPath(path);print('root',p.GetPath(),flush=True)
for prim in Usd.PrimRange(p):
 if prim.GetPath().pathString.count('/')>6:continue
 if prim.IsA(UsdGeom.Mesh) or prim.GetParent()==p or 'lamp' in prim.GetName().lower() or 'light' in prim.GetName().lower():
  box=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
  if not box.IsEmpty():print('BOX',prim.GetPath(),prim.GetTypeName(),tuple(round(float(x),2) for x in box.GetMin()),tuple(round(float(x),2) for x in box.GetMax()),flush=True)
print('DONE',flush=True)
