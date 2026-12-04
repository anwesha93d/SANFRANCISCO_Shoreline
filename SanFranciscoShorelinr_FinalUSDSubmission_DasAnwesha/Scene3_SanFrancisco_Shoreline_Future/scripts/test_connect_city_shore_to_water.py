import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import connect_city_shore_to_water as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path,Usd.Stage.LoadNone)
root=stage.GetRootLayer(); before=root.ExportToString(); end=stage.GetEndTimeCode()
water=stage.GetPrimAtPath(m.WATER)
a=water.GetAttribute('xformOp:translate'); samples=a.GetTimeSamples(); vals=[a.Get(t) for t in samples]
city=stage.GetPrimAtPath(m.CITY); matrix=UsdGeom.XformCache(0).GetLocalToWorldTransform(city)
m.apply(stage)
assert stage.GetEndTimeCode()==end
assert a.GetTimeSamples()==samples and [a.Get(t) for t in samples]==vals
assert UsdGeom.XformCache(0).GetLocalToWorldTransform(city)==matrix
assert UsdGeom.Imageable(stage.GetPrimAtPath(m.SLOPE)).ComputeVisibility()=='invisible'
try:
    m.apply(stage)
    raise AssertionError('duplicate did not fail')
except RuntimeError as e:
    assert 'already applied' in str(e)
assert root.ImportFromString(before) and root.ExportToString()==before
real_bbox=m._bbox; count=[0]
def break_validation(p,t):
    count[0]+=1
    if count[0]>3: raise RuntimeError('injected post-edit failure')
    return real_bbox(p,t)
m._bbox=break_validation
try:
    m.apply(stage)
    raise AssertionError('injected failure was not triggered')
except RuntimeError as e:
    assert 'injected post-edit failure' in str(e)
assert root.ExportToString()==before
print('PASS: shoreline connection, duplicate guard, preserved animation, exact automatic rollback; no save')
