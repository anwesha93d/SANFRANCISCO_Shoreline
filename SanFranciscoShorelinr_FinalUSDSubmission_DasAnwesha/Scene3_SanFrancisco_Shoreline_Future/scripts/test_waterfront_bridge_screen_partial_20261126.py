import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom
import preview_cloud_research_floatmeter_20261126 as previous
import waterfront_bridge_screen_partial_20261126 as new
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
previous.apply(s,previous.preflight(s))
bridge=s.GetPrimAtPath(new.BRIDGE).GetAttribute('xformOp:translate')
water=s.GetPrimAtPath(new.WATER).GetAttribute('xformOp:translate')
screen=s.GetPrimAtPath(new.DISPLAY).GetAttribute('xformOp:translate:displayPlacement')
scene=s.GetRootLayer().ExportToString();start=bridge.Get(0);water0=water.Get(0);pos={t:screen.Get(t) for t in (0,320,640,960,1240)}
new.apply(s)
marker=s.GetPrimAtPath(new.GUIDE.AppendChild('WaterRiseIndicator_20261126')).GetAttribute('xformOp:translate')
for t in (0,160,320,480,640,800,960,1120,1240):
 assert (bridge.Get(t)-start).GetLength()<1e-5
 assert abs(marker.Get(t)[1]-(water.Get(t)[1]-water0[1]))<1e-4
for t,v in pos.items():assert abs(screen.Get(t)[1]-v[1]-100)<1e-4
for i in (1,2):
 for n in ('BridgeAttachment','SlidingLink'):
  p=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_%02d/%s'%(i,n))
  assert UsdGeom.Imageable(p).ComputeVisibility()==UsdGeom.Tokens.invisible
print('PARTIAL_PASS: fixed bridge, indicator follows water, links hidden, screen raised; fog and animation not tested',flush=True)
assert s.GetRootLayer().ImportFromString(scene)
assert s.GetRootLayer().ExportToString()==scene
print('PARTIAL_PASS: exact layer restoration',flush=True)
