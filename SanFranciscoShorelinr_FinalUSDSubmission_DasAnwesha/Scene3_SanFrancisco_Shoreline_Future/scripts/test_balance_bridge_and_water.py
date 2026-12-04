import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
import balance_bridge_and_water as c
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(src,Usd.Stage.LoadNone);s.Load('/World/Golden_Gate_Bridge_Connected');root=s.GetRootLayer();before=root.ExportToString()
real=c._load
def patched(name,filename):
 m=real(name,filename)
 if filename=='reduce_water_reflections.py':
  def fail(stage,plan):raise RuntimeError('injected water failure')
  m.apply=fail
 return m
c._load=patched
try:
 try:c.apply_stage(s);raise AssertionError('failure not detected')
 except RuntimeError as e:assert 'injected water failure' in str(e)
finally:c._load=real
assert root.ExportToString()==before,'partial changes remained'
c.apply_stage(s)
assert s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected').GetAttribute('userProperties:bridgeOrangeContrast20261122').Get()
assert s.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader').GetAttribute('userProperties:softWaterReflections20261122').Get()
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS: both changes, full animation snapshots, injected failure rollback; stage not saved')
