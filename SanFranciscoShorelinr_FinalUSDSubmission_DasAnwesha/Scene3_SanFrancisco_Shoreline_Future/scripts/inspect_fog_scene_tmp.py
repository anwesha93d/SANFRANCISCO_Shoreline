import sys
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed'):s.Load(p)
for path in ('/World/Water','/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/SeaLevelDisplay_Installed'):
 p=s.GetPrimAtPath(path);b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange();print('BOUNDS',path,tuple(b.GetMin()),tuple(b.GetMax()),flush=True)
for path in ('/Waterfront_Full_View_Camera_20261123','/Waterfront_Highlight_Camera'):
 p=s.GetPrimAtPath(path)
 if p:
  x=UsdGeom.XformCache(0).GetLocalToWorldTransform(p);c=UsdGeom.Camera(p).GetCamera(0);print('CAM',path,'pos',x.ExtractTranslation(),'forward',x.TransformDir((0,0,-1)),'focal',c.focalLength,flush=True)
p=s.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
for a in p.GetAttributes():
 if a.GetName().startswith(('inputs:','info:mdl:sourceAsset')):print('SHADER',a.GetName(),a.Get(),flush=True)
