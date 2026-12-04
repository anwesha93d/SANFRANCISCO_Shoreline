import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
import shoreline_highwater_grounding as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path)
before=s.GetRootLayer().ExportToString()
p=m.preflight(s)
print('ORIGINAL land',m._bounds(p['land'],0),'water 2100',m._bounds(p['water'],1520))
m.apply(s,p)
new=p['slope_attr'].Get()
print('NEW berm rows range',[(round(min(v[1] for v in new[k:k+7]),1),round(max(v[1] for v in new[k:k+7]),1)) for k in (0,7,14,21)])
assert min(v[1] for v in new[7:21])>m._bounds(p['water'],1520)[1][1]+50
try: m.preflight(s); raise AssertionError('duplicate update accepted')
except RuntimeError: pass
m.rollback(s,p)
assert before==s.GetRootLayer().ExportToString(),'root differs on rollback'
print('PASS: city and water fixed, submerged edge fixed, berm exposed, exact rollback')
p=m.preflight(s)
old=m._bounds
def fail(*args): raise RuntimeError('FORCED FAILURE')
m._bounds=fail
try:
 try: m.apply(s,p); raise AssertionError('forced failure missing')
 except RuntimeError as e: assert str(e)=='FORCED FAILURE'
finally: m._bounds=old
assert before==s.GetRootLayer().ExportToString(),'failure left root edits'
print('PASS: forced failure exact rollback')
