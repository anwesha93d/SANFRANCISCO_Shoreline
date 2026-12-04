import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
for path in ('/World/Waterfront_Reference_Models/FIXED_curved_promenade','/World/Waterfront_Reference_Models/SEPARATE_connection_deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001'):
 p=s.GetPrimAtPath(path);r=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
 print('BOUND',path,tuple(r.GetMin()),tuple(r.GetMax()),flush=True)
