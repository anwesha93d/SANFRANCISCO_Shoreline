import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import apply_waterfront_changes_open_scene_20261126 as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Concept_GoldenGate_LeverLift','/Floating_Rise_Thermometer_20261126'):s.Load(Sdf.Path(p))
root=s.GetRootLayer();before=root.ExportToString();original=m._module
class Fail:
 @staticmethod
 def apply(stage):raise RuntimeError('injected verification failure')
def loader(name):return Fail if name=='combined_water_gauges_working_20261126' else original(name)
m._module=loader
try:m.apply_to_stage(s)
except RuntimeError as e:assert 'injected verification failure' in str(e)
else:raise AssertionError('Expected failure not raised')
assert root.ExportToString()==before
print('PASS wrapper rolls back earlier edits when later step fails',flush=True)
m._module=original;m.apply_to_stage(s)
assert s.GetPrimAtPath('/Waterfront_Bridge_Screen_Working_20261126')
assert s.GetPrimAtPath('/Combined_Water_Gauges_Working_20261126')
try:m.apply_to_stage(s)
except RuntimeError:pass
else:raise AssertionError('Repeated application should fail')
print('PASS partial changes and duplicate guard; no scene saved',flush=True)
