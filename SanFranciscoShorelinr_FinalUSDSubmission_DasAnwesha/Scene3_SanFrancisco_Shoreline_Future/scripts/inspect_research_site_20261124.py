import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/Waterfront_Pedestrian_Preview','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):
 s.Load(Sdf.Path(path));prim=s.GetPrimAtPath(path);print('ROOT',path,bool(prim),flush=True)
 if prim:
  for t in (0,620,1120,1240):
   r=UsdGeom.BBoxCache(t,['default','render','proxy']).ComputeWorldBound(prim).ComputeAlignedRange()
   print(' BOUNDS',t,tuple(round(x,1) for x in r.GetMin()),tuple(round(x,1) for x in r.GetMax()),flush=True)
  for a in prim.GetAttributes():
   if a.GetName().startswith('xformOp'):
    print(' ATTR',a.GetName(),a.Get(),a.GetTimeSamples()[:12],flush=True)
print('PASS SITE INVENTORY',flush=True)
