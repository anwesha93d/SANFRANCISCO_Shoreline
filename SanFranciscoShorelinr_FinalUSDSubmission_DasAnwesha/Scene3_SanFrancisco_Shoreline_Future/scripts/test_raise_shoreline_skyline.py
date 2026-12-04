import sys, types, importlib.util
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd, UsdGeom
omni=types.ModuleType('omni');omni.usd=types.ModuleType('omni.usd');sys.modules['omni']=omni;sys.modules['omni.usd']=omni.usd
source=Sdf.Layer.FindOrOpen(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
layer=Sdf.Layer.CreateAnonymous('skyline_test.usda');layer.TransferContent(source)
stage=Usd.Stage.Open(layer)
module_path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\raise_shoreline_skyline.py'
spec=importlib.util.spec_from_file_location('shoreheight',module_path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
water=stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
before=[water.Get(t) for t in (0,660,1400,1520)]
mod.raise_skyline(stage)
assert before==[water.Get(t) for t in (0,660,1400,1520)]
city=stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement')
assert abs(city.GetAttribute('userProperties:heightExaggeration').Get()-2.5)<1e-6
try: mod.raise_skyline(stage)
except RuntimeError as e: assert 'already exists' in str(e)
else: raise AssertionError('Repeat did not stop')
print('PASS: skyline enlarged, water retained, duplicate blocked')
layer2=Sdf.Layer.CreateAnonymous('skyline_rollback.usda');layer2.TransferContent(source)
stage2=Usd.Stage.Open(layer2)
snapshot=layer2.ExportToString()
original_cache=mod.UsdGeom.BBoxCache
calls=[0]
def failing_cache(*args,**kwargs):
 calls[0]+=1
 if calls[0]==6: raise RuntimeError('injected failure')
 return original_cache(*args,**kwargs)
mod.UsdGeom.BBoxCache=failing_cache
try:
 try: mod.raise_skyline(stage2)
 except RuntimeError as e: assert 'injected failure' in str(e)
 else: raise AssertionError('Failure injection did not fail')
finally: mod.UsdGeom.BBoxCache=original_cache
assert snapshot==layer2.ExportToString(), 'Rollback did not restore original root layer'
print('PASS: injected failure rolled back exactly')
