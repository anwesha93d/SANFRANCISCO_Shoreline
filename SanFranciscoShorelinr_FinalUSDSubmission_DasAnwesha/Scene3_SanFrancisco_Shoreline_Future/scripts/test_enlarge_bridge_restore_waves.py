import os,sys
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
import reduce_water_reflections as soft
import enlarge_bridge_restore_waves as m

stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',load=Usd.Stage.LoadNone)
stage.Load('/World/Golden_Gate_Bridge_Connected')
shader=stage.GetPrimAtPath(soft.SHADER);source=shader.GetAttribute('info:mdl:sourceAsset').Get()
if 'water_soft_reflection.mdl' not in source.path.lower():
    plan=soft.preflight(stage);soft.apply(stage,plan)
root=stage.GetRootLayer();before=root.ExportToString()
old=m._load
def failing(name,file):
    module=old(name,file)
    if file=='restore_previous_wave_detail.py':
        def fail(stage,plan):raise RuntimeError('injected failure')
        module.apply=fail
    return module
m._load=failing
try:
    m.apply_stage(stage)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:assert 'injected failure' in str(e)
assert root.ExportToString()==before
m._load=old;m.apply_stage(stage)
assert 'water_ocean_material_reference.mdl' in shader.GetAttribute('info:mdl:sourceAsset').Get().path.lower()
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS combined restoration and exact rollback; scene not saved.')
