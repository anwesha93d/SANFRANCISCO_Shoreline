import sys, types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd, UsdGeom
scene = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
source=Sdf.Layer.FindOrOpen(scene)
clone=Sdf.Layer.CreateAnonymous('test_lamps.usda'); clone.TransferContent(source)
stage=Usd.Stage.Open(clone, Usd.Stage.LoadNone); stage.SetEditTarget(clone)
stage.GetPrimAtPath('/World/Waterfront_Reference_Models').Load()
omni=types.ModuleType('omni'); omni.usd=types.ModuleType('omni.usd')
omni.usd.get_context=lambda: types.SimpleNamespace(get_stage=lambda: stage)
sys.modules['omni']=omni; sys.modules['omni.usd']=omni.usd
script=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\animate_overlook_lamps.py'
code=open(script,encoding='utf-8').read()
exec(compile(code,script,'exec'),{'__name__':'__main__'})
for suffix in ('','_01','_02','_03'):
    p=stage.GetPrimAtPath('/World/__TierPathLight'+suffix)
    a=p.GetAttribute('xformOp:translate')
    assert abs(a.Get(200)[1]-a.Get(0)[1]-18.288)<1e-5
    assert abs(a.Get(700)[1]-a.Get(0)[1]-134.112)<1e-5
for suffix in ('_04','_05'):
    assert not stage.GetPrimAtPath('/World/__TierPathLight'+suffix).GetAttribute('xformOp:translate').GetTimeSamples()
try:
    exec(compile(code,script,'exec'),{'__name__':'__main__'})
    raise AssertionError('Expected repeat guard')
except RuntimeError as e:
    assert 'already animated' in str(e), str(e)
print('PASS: deck lamps follow deck; shore lamps unchanged; repeat guard works')
