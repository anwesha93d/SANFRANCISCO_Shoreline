import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
for p in ['/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001','/World/Waterfront_Reference_Models/SEPARATE_connection_deck','/World/Waterfront_Reference_Models/FIXED_curved_promenade','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Guided_Floating_Flood_Barrier_20261123']:
 prim=s.GetPrimAtPath(p)
 if not prim:print('MISSING',p);continue
 b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(prim).ComputeAlignedRange()
 print('BOUNDS',p,prim.GetTypeName(),'children',[(str(v.GetName()),str(v.GetTypeName())) for v in prim.GetChildren()],tuple(round(x,2) for x in b.GetMin()),tuple(round(x,2) for x in b.GetMax()),flush=True)
print('DONE',flush=True)
