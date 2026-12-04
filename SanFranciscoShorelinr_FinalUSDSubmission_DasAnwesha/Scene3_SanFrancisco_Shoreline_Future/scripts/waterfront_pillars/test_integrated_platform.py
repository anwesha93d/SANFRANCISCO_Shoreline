import sys, types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd, UsdGeom

scene = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
source = Sdf.Layer.FindOrOpen(scene)
assert source
clone = Sdf.Layer.CreateAnonymous('test_platform.usda')
clone.TransferContent(source)
stage = Usd.Stage.Open(clone)
stage.SetEditTarget(clone)
ctx = types.SimpleNamespace(get_stage=lambda: stage)
omni = types.ModuleType('omni')
omni.usd = types.ModuleType('omni.usd')
omni.usd.get_context = lambda: ctx
sys.modules['omni'] = omni
sys.modules['omni.usd'] = omni.usd
script = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_waterfront_platform.py'
with open(script, encoding='utf-8') as f:
    exec(compile(f.read(), script, 'exec'), {'__name__':'__main__'})
assert not stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode').IsActive()
ref = stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
assert 'Telescoping' in ref.GetMetadata('payload').GetAppliedItems()[0].assetPath
assert stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_telescoping_rod')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
def y(frame):
    return UsdGeom.XformCache(Usd.TimeCode(frame)).GetLocalToWorldTransform(deck).ExtractTranslation()[1]
assert abs((y(200)-y(0))-18.288) < .001
assert abs((y(700)-y(0))-134.112) < .001
print('INTEGRATED PLATFORM TEST PASSED')

# A pre-existing deck key triggers a guarded failure after the payload swap.
# Confirm that exact previous payload and active opinions are restored.
clone2 = Sdf.Layer.CreateAnonymous('rollback_platform.usda')
clone2.TransferContent(source)
stage = Usd.Stage.Open(clone2)
stage.SetEditTarget(clone2)
conflict = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck').GetAttribute('xformOp:translate')
conflict.Set(conflict.Get(), 100)
node_spec = clone2.GetPrimAtPath('/World/PushGraph/WaterCurveNode')
ref_spec = clone2.GetPrimAtPath('/World/Waterfront_Reference_Models')
active_before = (node_spec.HasInfo('active'), node_spec.GetInfo('active') if node_spec.HasInfo('active') else None)
payload_before = str(ref_spec.GetInfo('payload'))
try:
    with open(script, encoding='utf-8') as f:
        exec(compile(f.read(), script, 'exec'), {'__name__':'__main__'})
    raise AssertionError('Expected conflict failure')
except RuntimeError as e:
    assert 'Existing movement keys' in str(e), str(e)
assert (node_spec.HasInfo('active'), node_spec.GetInfo('active') if node_spec.HasInfo('active') else None) == active_before
assert str(ref_spec.GetInfo('payload')) == payload_before
assert stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode').IsActive()
assert conflict.GetTimeSamples() == [100.0]
print('INTEGRATED ROLLBACK TEST PASSED')
