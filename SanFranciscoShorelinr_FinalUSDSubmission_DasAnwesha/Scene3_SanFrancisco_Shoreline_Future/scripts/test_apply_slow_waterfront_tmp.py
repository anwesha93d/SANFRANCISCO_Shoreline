"""Isolated integration and rollback exercise; never saves a project."""
import importlib.util
from pathlib import Path
from pxr import Sdf, Usd, UsdGeom

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
spec=importlib.util.spec_from_file_location('slow_update',folder/'apply_slow_waterfront.py')
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

def isolated():
    original=Sdf.Layer.FindOrOpen(source)
    assert original
    layer=Sdf.Layer.CreateAnonymous('waterfront_timing_test.usda')
    layer.TransferContent(original)
    stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone)
    for path in ('/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Person_Promenade_Test'):
        if stage.GetPrimAtPath(path): stage.Load(path)
    stage.SetEditTarget(layer)
    return stage

s=isolated()
assert s.GetEndTimeCode()==700
print('TEST: invoking coordinated update')
mod.apply_update(s)
assert s.GetEndTimeCode()==1940
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
v0=water.Get(0)[1]
for t,expected in [(0,0),(400,18.288),(700,44.196),(1400,134.112),(1460,134.112),(1520,134.112),(1730,44.196),(1940,0)]:
    assert abs(water.Get(t)[1]-v0-expected)<.002,(t,water.Get(t),expected)
wave=s.GetPrimAtPath(mod.WAVE_PATH).GetAttribute(mod.WAVE_NAME)
assert wave.GetTimeSamples()==mod.NEW_WAVE_TIMES
assert abs(wave.Get(1520)-7.6)<.001 and abs(wave.Get(1940)-9.7)<.001
assert s.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts')
assert s.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck/MountedDeckLights')
print('PASS: fully coordinated retime and checks')

# Deliberately fail after scene/display/wave updates and assert exact rollback.
s=isolated()
before=s.GetRootLayer().ExportToString()
real_load=mod._load
class FailingPerson:
    def prepare_person_loop(self,stage): return {'test':True}
    def apply_person_loop(self,plan): raise RuntimeError('deliberate integration failure')
    def rollback_person_loop(self,plan): raise AssertionError('apply did not succeed')
def mock_load(name,path):
    return FailingPerson() if name=='waterfront_person_timing' else real_load(name,path)
mod._load=mock_load
try:
    mod.apply_update(s)
    raise AssertionError('Expected a deliberate failure')
except RuntimeError as exc:
    assert 'deliberate integration failure' in str(exc),str(exc)
after=s.GetRootLayer().ExportToString()
assert after==before,'rollback changed authored root layer'
print('PASS: exact transaction rollback after injected failure')
