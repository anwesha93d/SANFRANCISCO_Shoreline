import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd
import preview_cloud_research_floatmeter_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s);load=m._load
def injected(name):
 mod=load(name)
 if name=='preview_research_thermometer_20261124':
  def fail(stage,plan):raise RuntimeError('injected gauge failure')
  mod.apply=fail
 return mod
m._load=injected
try:
 m.apply(s,plan)
 raise AssertionError('Expected failure')
except RuntimeError as e:
 assert 'injected gauge failure' in str(e),str(e)
assert root.ExportToString()==before
assert not s.GetPrimAtPath(m.CLOUD) and not s.GetPrimAtPath(m.PODIUM) and not s.GetPrimAtPath(m.METER) and not s.GetPrimAtPath(m.CROWD)
print('PASS late injected failure restores exact scene, including relocated display',flush=True)
