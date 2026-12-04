import sys,types
from unittest.mock import patch
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom,Gf
folder=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
asset=folder+r'\3-TierPathLight.usd'
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
layer=Sdf.Layer.CreateAnonymous('test.usda');layer.TransferContent(Sdf.Layer.FindOrOpen(src))
stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone);root=stage.GetRootLayer();stage.SetEditTarget(root)
ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models');ref.Load()
print('REF',ref.IsLoaded(),ref.GetMetadata('payload'),'pave',stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving'))
paths=['/World/__TierPathLight'+suffix for suffix in ('','_01','_02','_03')]
for path in paths:
 p=stage.GetPrimAtPath(path);p.GetPayloads().SetPayloads([Sdf.Payload(asset)]);p.Load()
context=types.SimpleNamespace(get_stage=lambda:stage,get_selection=lambda:types.SimpleNamespace(get_selected_prim_paths=lambda:[]))
omni=types.ModuleType('omni');omni.__path__=[];usd=types.ModuleType('omni.usd');usd.get_context=lambda:context;omni.usd=usd
sys.modules['omni']=omni;sys.modules['omni.usd']=usd
code=compile(open(folder+r'\conditional_seat_deck_lamps.py',encoding='utf8').read(),'conditional_seat_deck_lamps.py','exec')
attr=stage.GetPrimAtPath(paths[0]).GetAttribute('xformOp:translate');times=attr.GetTimeSamples()
before=[attr.Get(t) for t in times];exec(code,{})
assert [attr.Get(t) for t in times]==before,'unexpected no-op change'
for t in times:
 v=attr.Get(t);attr.Set(type(v)(v[0],v[1]-10,v[2]),t)
lowered=[attr.Get(t) for t in times];default=attr.Get()
real=UsdGeom.BBoxCache;count=[0]
def failed_cache(*args,**kwargs):
 count[0]+=1
 if count[0]>32: raise RuntimeError('intentional validation failure')
 return real(*args,**kwargs)
try:
 with patch.object(UsdGeom,'BBoxCache',failed_cache): exec(code,{})
except RuntimeError as e: assert 'intentional' in str(e)
else: raise AssertionError('expected failure')
assert [attr.Get(t) for t in times]==lowered and attr.Get()==default,'rollback lost positions'
exec(code,{})
floor=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving');body=stage.GetPrimAtPath(paths[0]+'/Body')
for t in times:
 c=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]);a=c.ComputeWorldBound(floor).ComputeAlignedRange();b=c.ComputeWorldBound(body).ComputeAlignedRange(); assert b.GetMin()[1]>=a.GetMax()[1]-0.51
print('PASS: no-op for clear bodies, repaired penetration, post-write rollback preserved values')
