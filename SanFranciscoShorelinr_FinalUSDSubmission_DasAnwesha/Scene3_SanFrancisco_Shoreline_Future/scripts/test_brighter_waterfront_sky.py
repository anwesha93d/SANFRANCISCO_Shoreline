import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import fix_waterfront_daylight as previous
import brighter_waterfront_sky as tune
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(p,Usd.Stage.LoadNone)
stage.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
previous.apply(stage,previous.preflight(stage))
root=stage.GetRootLayer();before=root.ExportToString();plan=tune.preflight(stage)
original=tune._animation
tune._animation=lambda s: ('injected',)
try:
    tune.apply(stage,plan)
    raise AssertionError('Expected injected failure.')
except RuntimeError as e:
    assert 'animation or timeline changed' in str(e),str(e)
finally:
    tune._animation=original
assert root.ExportToString()==before
plan=tune.preflight(stage);tune.apply(stage,plan)
assert stage.GetPrimAtPath(tune.SKY).GetAttribute('inputs:texture:file').Get().resolvedPath
assert abs(stage.GetPrimAtPath(tune.SKY).GetAttribute('inputs:exposure').Get()-9.3)<1e-4
assert abs(stage.GetPrimAtPath(tune.SUN).GetAttribute('inputs:exposure').Get()-9.25)<1e-4
assert tune._animation(stage)==plan['animation']
try:tune.preflight(stage);raise AssertionError('Duplicate not guarded')
except RuntimeError:pass
tune.rollback(stage,plan);assert root.ExportToString()==before
print('PASS brighter sky, unchanged animation, injected failure, duplicate guard and exact rollback; no stage saved')
