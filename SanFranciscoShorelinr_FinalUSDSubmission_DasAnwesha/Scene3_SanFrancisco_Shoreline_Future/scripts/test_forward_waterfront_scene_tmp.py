"""Exercise forward timeline and recovery on an anonymous project copy."""
import importlib.util
from pathlib import Path
from pxr import Sdf, Usd

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
def load(name, filename):
    spec=importlib.util.spec_from_file_location(name,folder/filename)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
fwd=load('forward_waterfront', 'forward_waterfront_scene.py')
old=load('slow_waterfront', 'apply_slow_waterfront.py')
original=Sdf.Layer.FindOrOpen(source);assert original
layer=Sdf.Layer.CreateAnonymous('test_forward.usda');layer.TransferContent(original)
stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Person_Promenade_Test'):
    if stage.GetPrimAtPath(path):stage.Load(path)
stage.SetEditTarget(layer)
if abs(stage.GetEndTimeCode()-700)<1e-6:
    old.apply_update(stage)
assert abs(stage.GetEndTimeCode()-1940)<1e-6
before=layer.ExportToString()
plan=fwd.preflight(stage)
fwd.apply(stage,plan)
water=stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
for t,rise in [(0,0),(400,18.288),(660,39.9288),(1400,134.112),(1460,134.112),(1520,134.112)]:
    assert abs(water.Get(t)[1]-water.Get(0)[1]-rise)<.002,(t,water.Get(t),rise)
assert water.GetTimeSamples()==fwd.FORWARD_TIMES
fwd.rollback(stage,plan)
assert layer.ExportToString()==before,'Root layer not restored exactly.'
print('PASS: forward-only monotonic water, synchronized deck and exact rollback')
