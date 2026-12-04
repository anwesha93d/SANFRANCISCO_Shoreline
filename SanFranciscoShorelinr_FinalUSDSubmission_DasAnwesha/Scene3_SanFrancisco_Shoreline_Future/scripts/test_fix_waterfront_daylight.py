import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf,UsdGeom
import fix_waterfront_daylight as m
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
root=s.GetRootLayer();before=root.ExportToString()
plan=m.preflight(s)
original=m._animation_snapshot
m._animation_snapshot=lambda stage: ('injected failure',)
try:
 m.apply(s,plan)
 raise AssertionError('Injected failure did not happen')
except RuntimeError as e:
 assert 'animation or timeline changed' in str(e)
finally: m._animation_snapshot=original
assert root.ExportToString()==before
plan=m.preflight(s);snapshot=plan['animation']
m.apply(s,plan)
assert s.GetPrimAtPath(m.SKY_PATH).GetAttribute('inputs:texture:file').Get().resolvedPath
assert s.GetPrimAtPath(m.SUN_PATH).GetAttribute('inputs:exposure').Get()==9
assert UsdGeom.Imageable(s.GetPrimAtPath(m.OLD_DOME)).ComputeVisibility(0)==UsdGeom.Tokens.invisible
assert m._animation_snapshot(s)==snapshot
try:m.preflight(s);raise AssertionError('Repeated installation was not rejected')
except RuntimeError:pass
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS daylight sky resolves, animation unchanged, injected failure rollback and duplicate rejected; no stage saved')
