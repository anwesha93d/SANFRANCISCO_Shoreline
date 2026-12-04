import importlib.util
from pathlib import Path
from pxr import Usd
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
prior=load('past_timeline_fog_swans_birds.py','prior');m=load('past_subtle_fog_golden_hour.py','fix')
base=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past');prior.SWAN=base/'assets'/'swan'/'past_swan.usdc';prior.FLOW_HELPER=base/'scripts'/'past_slow_ocean_and_white_flow_fog.py';m.SKY=base/'assets'/'qwantani_sunset_puresky_1k.hdr'
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
s=Usd.Stage.Open(str(base/'SanFrancisco_Past.usd'));settings=Settings();prior.apply(s,settings)
timeline=(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond());shader=s.GetPrimAtPath('/Past_Realistic_Ocean_20261129/Looks/Ocean/Shader');wave=shader.GetAttribute('inputs:level_progressive_v_motion');times=wave.GetTimeSamples();values=[wave.Get(t) for t in times];swan=s.GetPrimAtPath('/Past_Wildlife_And_Fog_20261129/Swan_1').GetAttribute('xformOp:translate');sw=[swan.Get(t) for t in (0,200,400)]
a=m.apply(s,settings);assert a.Get() is True;a.Set(False)
assert s.GetPrimAtPath(m.ROOT+'/flowRender/rayMarch/cloud').GetAttribute('densityMultiplier').Get()<.06
assert sum(bool(s.GetPrimAtPath(m.ROOT+'/Bank_%02d'%i).GetAttribute('enabled').Get()) for i in range(9))==5
assert s.GetPrimAtPath('/Environment/Sky').GetAttribute('inputs:texture:file').Get().path.endswith('qwantani_sunset_puresky_1k.hdr')
assert timeline==(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond()) and [wave.Get(t) for t in times]==values and [swan.Get(t) for t in (0,200,400)]==sw
assert a.Get() is False;m.apply(s,settings);print('PASS: light fog, golden-hour sky, cleared Flow, preserved animation')
