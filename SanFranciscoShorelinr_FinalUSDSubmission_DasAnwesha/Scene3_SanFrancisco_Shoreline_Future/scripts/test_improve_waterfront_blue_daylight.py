import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import fix_waterfront_daylight as previous
import improve_waterfront_blue_daylight as combined

p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(p,Usd.Stage.LoadNone)
stage.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
previous.apply(stage,previous.preflight(stage))
root=stage.GetRootLayer();before=root.ExportToString();loader=combined._load
def fail_loader(name,filename):
    mod=loader(name,filename)
    if name=='waterfront_blue_water':
        def fail(stage,plan): raise RuntimeError('injected failure after sky')
        mod.apply=fail
    return mod
combined._load=fail_loader
try:
    combined.apply_stage(stage)
    raise AssertionError('Expected injected failure')
except RuntimeError as e: assert 'injected failure' in str(e),str(e)
finally: combined._load=loader
assert root.ExportToString()==before
combined.apply_stage(stage)
assert stage.GetPrimAtPath('/Environment/Sky').GetAttribute('inputs:texture:file').Get().resolvedPath
assert abs(stage.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader').GetAttribute('inputs:water_tint').Get()-.72)<1e-6
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS daylight and water update, injected failure, exact restoration; no stage saved')
