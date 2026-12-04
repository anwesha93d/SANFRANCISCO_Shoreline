import os,sys
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
import balance_city_skyline as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s)
assert len(plan['prims'])==7 and len(plan['shaders'])==11
city_before=m._bbox(s.GetPrimAtPath(m.CITY));m.apply(s,plan)
after=m._bbox(s.GetPrimAtPath(m.CITY));b=plan['base']
assert abs(after.GetMax()[1]-(b+(city_before.GetMax()[1]-b)*m.FACTOR))<.01
for i in range(5):
    p=s.GetPrimAtPath(m.GROUND.AppendChild('Foundation_%02d'%i))
    assert p.GetAttribute('xformOp:transform:skylineBalance')
assert m._snapshot(s)==plan['snapshot']
try:m.preflight(s);raise AssertionError('duplicate unexpectedly accepted')
except RuntimeError:pass
assert root.ImportFromString(before) and root.ExportToString()==before
plan=m.preflight(s)
old=m._snapshot;calls=[0]
def fail(stage):
    calls[0]+=1
    if calls[0]>0: raise RuntimeError('injected failure')
    return old(stage)
m._snapshot=fail
try:
    m.apply(s,plan)
    raise AssertionError('failure not triggered')
except RuntimeError as e: assert 'injected failure' in str(e)
finally:m._snapshot=old
assert root.ExportToString()==before
print('PASS city height, material, alignments, unchanged timeline and exact rollback')
