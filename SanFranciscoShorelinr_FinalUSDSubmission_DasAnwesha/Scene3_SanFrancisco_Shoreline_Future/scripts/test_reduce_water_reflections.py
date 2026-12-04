import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
import reduce_water_reflections as m

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone); root=s.GetRootLayer(); before=root.ExportToString()
plan=m.preflight(s)
old=m._animation
def fail(stage): raise RuntimeError('injected post-write failure')
m._animation=fail
try:
    m.apply(s,plan)
    raise AssertionError('injected failure was not triggered')
except RuntimeError as e:
    assert 'injected post-write failure' in str(e)
finally:
    m._animation=old
assert root.ExportToString()==before
plan=m.preflight(s);m.apply(s,plan)
assert s.GetPrimAtPath(m.SHADER).GetAttribute('info:mdl:sourceAsset').Get().resolvedPath
assert m._animation(s)==plan['animation']
try:
    m.preflight(s)
    raise AssertionError('Duplicate not rejected')
except RuntimeError: pass
m.rollback(s,plan)
assert root.ExportToString()==before
print('PASS: softer shader assignment, unchanged animations, duplicate guard and exact rollback; stage not saved.')
