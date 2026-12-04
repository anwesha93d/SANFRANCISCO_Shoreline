import importlib.util
from pathlib import Path
from pxr import Usd,UsdSkel
def load(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
prior=load('past_timeline_fog_swans_birds.py','prior');gold=load('past_subtle_fog_golden_hour.py','gold');m=load('past_cinematic_sun_swans_fog.py','cinematic')
base=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past');prior.SWAN=base/'assets/swan/past_swan.usdc';prior.FLOW_HELPER=base/'scripts/past_slow_ocean_and_white_flow_fog.py';gold.SKY=base/'assets/qwantani_sunset_puresky_1k.hdr';m.ASSETS=base/'assets/rigged_swan'
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
s=Usd.Stage.Open(str(base/'SanFrancisco_Past.usd'));settings=Settings();prior.apply(s,settings)
if not s.GetPrimAtPath(gold.MARK):
 clear=gold.apply(s,settings)
 if clear:clear.Set(False)
print('START ADJUST')
clear=m.apply(s,settings);assert clear.Get();clear.Set(False)
assert s.GetEndTimeCode()==400
for name in ('WaterSwan','WalkingSwan'):
 p=s.GetPrimAtPath(m.ROOT+'/'+name+'/Model');anims=[a for a in Usd.PrimRange(p) if a.IsA(UsdSkel.Animation)];print(name,'animations',[(str(a.GetPath()),len(a.GetAttribute('rotations').GetTimeSamples())) for a in anims]);assert anims and len(anims[0].GetAttribute('rotations').GetTimeSamples())>10
assert s.GetPrimAtPath('/Environment/DistantLight').GetAttribute('xformOp:rotateXYZ').GetTimeSamples()
assert s.GetPrimAtPath(m.FLOW+'/flowRender/rayMarch/cloud').GetAttribute('densityMultiplier').Get()>.1
m.apply(s,settings);print('PASS cinematic scene, swan rigs, fog and timeline')
