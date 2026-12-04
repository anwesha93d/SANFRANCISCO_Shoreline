import os
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS'] = '0'
from pxr import Sdf, Usd, UsdGeom
import fix_display_loop_and_test_person as m

PATH = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage = Usd.Stage.Open(PATH, Usd.Stage.LoadNone)
if not stage.GetPrimAtPath('/Waterfront_Pedestrian_Preview'):
    # The saved stage can predate the user's unsaved walking preview.  A local
    # stub is enough to exercise the visibility guard; it is never saved.
    UsdGeom.Xform.Define(stage, '/Waterfront_Pedestrian_Preview')
root = stage.GetRootLayer()
before = root.ExportToString()
old_loader = m._load

def injected_loader(name, path):
    module = old_loader(name, path)
    if name == 'enlarge_waterfront_meter':
        def fail(stage, plan):
            raise RuntimeError('injected failure after hiding test person')
        module.apply = fail
    return module

m._load = injected_loader
try:
    m.apply_stage(stage)
    raise AssertionError('Injected failure did not trigger')
except RuntimeError as error:
    assert 'injected failure' in str(error), str(error)
finally:
    m._load = old_loader
assert root.ExportToString() == before, 'Failed update did not restore original layer'
original = m.apply_stage(stage)
old = stage.GetPrimAtPath('/Person_Promenade_Test')
assert old and UsdGeom.Imageable(old).ComputeVisibility(0) == UsdGeom.Tokens.invisible
assert stage.GetPrimAtPath('/Waterfront_Pedestrian_Preview')
assert stage.GetEndTimeCode() == 1240
m._restore(stage, original)
assert root.ExportToString() == before
print('PASS: combined update, old figure hidden, timeline intact, injected failure, exact restoration; nothing saved')
