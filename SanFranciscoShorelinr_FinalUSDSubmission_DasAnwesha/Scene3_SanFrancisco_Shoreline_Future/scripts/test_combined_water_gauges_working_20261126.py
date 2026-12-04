import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_cloud_research_floatmeter_20261126 as old
import waterfront_bridge_screen_partial_20261126 as bridge
import combined_water_gauges_working_20261126 as combined
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
old.apply(s,old.preflight(s));bridge.apply(s);before=s.GetRootLayer().ExportToString();combined.apply(s)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');base=water.Get(0)[1]
marker=s.GetPrimAtPath(combined.GUIDE.AppendChild('WaterRiseIndicator_20261126')).GetAttribute('xformOp:translate')
fill=s.GetPrimAtPath(combined.METER.AppendChild('RiseFill')).GetAttribute('xformOp:scale')
for t in (0,160,320,480,640,800,960,1120,1240):
 rise=water.Get(t)[1]-base
 assert abs(marker.Get(t)[1]-rise)<.001 and abs(fill.Get(t)[1]-max(.1,1.5*rise))<.02
for name in ('ReadingTitle_20261126','ReadingBaseline_20261126','ReadingUnits_20261126'):
 assert s.GetPrimAtPath(combined.METER.AppendChild(name))
assert UsdGeom.Imageable(s.GetPrimAtPath(combined.METER.AppendChild('Title'))).ComputeVisibility()=='invisible'
print('PARTIAL_PASS ruler and thermometer agree with water at each water key; label geometry exists; visual review pending',flush=True)
assert s.GetRootLayer().ImportFromString(before) and s.GetRootLayer().ExportToString()==before
print('PARTIAL_PASS exact rollback',flush=True)
