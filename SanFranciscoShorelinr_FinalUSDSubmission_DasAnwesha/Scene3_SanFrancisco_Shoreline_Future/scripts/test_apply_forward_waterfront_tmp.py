"""Test coordinated forward timing on an anonymous copy; never saves a project."""
import importlib.util
from pathlib import Path
from pxr import Sdf, Usd

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
def load(name, filename):
    spec=importlib.util.spec_from_file_location(name,folder/filename)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
forward=load('test_forward_update','apply_forward_waterfront.py')
old=load('test_slow_update','apply_slow_waterfront.py')

def isolated():
    original=Sdf.Layer.FindOrOpen(source)
    assert original
    layer=Sdf.Layer.CreateAnonymous('test_forward_coordinator.usda')
    layer.TransferContent(original)
    stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone)
    for path in ('/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Person_Promenade_Test'):
        if stage.GetPrimAtPath(path): stage.Load(path)
    stage.SetEditTarget(layer)
    if abs(stage.GetEndTimeCode()-700)<1e-6: old.apply_update(stage)
    assert abs(stage.GetEndTimeCode()-1940)<1e-6
    return stage

class MockTimeline:
    def __init__(self,stage,fail_once=False):
        self.stage=stage;self.loop=True;self.zoom=(2.0,20.0);self.current=14.0;self.fail=fail_once
    def is_playing(self): return False
    def is_looping(self): return self.loop
    def is_zoomed(self): return True
    def get_zoom_start_time(self): return self.zoom[0]
    def get_zoom_end_time(self): return self.zoom[1]
    def get_current_time(self): return self.current
    def set_end_time(self,value): self.stage.SetEndTimeCode(value*60)
    def set_looping(self,value): self.loop=value
    def set_zoom_range(self,a,b): self.zoom=(a,b)
    def clear_zoom(self): self.zoom=(0.0,self.stage.GetEndTimeCode()/60)
    def set_current_time(self,value):
        if self.fail:
            self.fail=False
            raise RuntimeError('deliberate timeline failure')
        self.current=value

s=isolated();tl=MockTimeline(s)
forward.apply_forward(s,tl)
assert s.GetEndTimeCode()==1520 and tl.loop is False and tl.current==0
assert tl.zoom==(0.0,1520/60)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
base=water.Get(0)[1];last=None
for t in range(1521):
    val=water.Get(t)[1]-base
    assert last is None or val>=last-1e-5,(t,last,val)
    last=val
assert abs(water.Get(660)[1]-base-39.9288)<.002
assert abs(water.Get(1400)[1]-base-134.112)<.002
assert abs(water.Get(1520)[1]-base-134.112)<.002
assert abs(water.Get(1940)[1]-base-134.112)<.002
wave=s.GetPrimAtPath(forward.WAVE_PATH).GetAttribute(forward.WAVE_NAME)
assert wave.GetTimeSamples()==[0.0,1400.0,1520.0]
assert s.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts')
print('PASS: whole-scene forward timing, hold, no loop, and exact sample checks')

s=isolated();tl=MockTimeline(s,fail_once=True)
before=s.GetRootLayer().ExportToString()
try:
    forward.apply_forward(s,tl)
    raise AssertionError('Expected deliberate failure')
except RuntimeError as exc:
    assert 'deliberate timeline failure' in str(exc),str(exc)
assert s.GetRootLayer().ExportToString()==before,'Root layer did not restore exactly'
assert tl.loop is True and tl.zoom==(2.0,20.0) and tl.current==14.0
print('PASS: exact root and timeline rollback after injected failure')
