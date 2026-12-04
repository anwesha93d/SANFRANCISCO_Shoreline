import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
import adjust_water_blue_tint as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone);root=s.GetRootLayer();before=root.ExportToString()
plan=m.preflight(s)
old=m._animation
def failure(stage):
    raise RuntimeError('injected post-write failure')
m._animation=failure
try:
    m.apply(s,plan)
    raise AssertionError('expected injected failure')
except RuntimeError as e:
    assert 'injected post-write failure' in str(e)
finally:m._animation=old
assert root.ExportToString()==before
plan=m.preflight(s); m.apply(s,plan)
assert abs(s.GetPrimAtPath(m.SHADER).GetAttribute('inputs:water_tint').Get()-m.BLUE_TINT)<1e-6
assert m._animation(s)==plan['animation']
try:
    m.preflight(s)
    raise AssertionError('duplicate not guarded')
except RuntimeError:pass
m.rollback(s,plan)
assert root.ExportToString()==before
print('PASS: water tint, animation unchanged, duplicate guard and exact rollback; stage not saved.')
