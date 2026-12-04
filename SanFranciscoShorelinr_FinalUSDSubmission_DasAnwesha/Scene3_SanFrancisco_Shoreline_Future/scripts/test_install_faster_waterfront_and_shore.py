import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, Sdf
import install_faster_waterfront_and_shore as combined

path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage = Usd.Stage.Open(path, Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models', '/World/Golden_Gate_Bridge_Connected',
          '/World/Moss_Rock_14_Free_Rock_Pack_Vol', '/World/Moss_Rock_06_Free_Rock_Pack_Vol',
          '/SeaLevelDisplay_Installed', '/Person_Promenade_Test'):
    stage.Load(Sdf.Path(p))
root = stage.GetRootLayer()
before = root.ExportToString()

load = combined._load
def inject(name, filename):
    module = load(name, filename)
    if name == 'waterfront_fast_update':
        def fail(stage, plan):
            raise RuntimeError('injected timing failure')
        module.apply = fail
    return module
combined._load = inject
try:
    combined.apply_stage(stage)
    raise AssertionError('Injected failure did not fail.')
except RuntimeError as error:
    assert 'injected timing failure' in str(error), str(error)
assert root.ExportToString() == before, 'Failed update did not restore the root layer.'
combined._load = load
assert combined.apply_stage(stage) == before
assert stage.GetEndTimeCode() == 1240
assert stage.GetPrimAtPath('/World/ForegroundTexturedShoreRocks/Rock_16')
assert root.ImportFromString(before)
assert root.ExportToString() == before
print('PASS: combined update, injected failure, exact restoration; disk was not saved.')
