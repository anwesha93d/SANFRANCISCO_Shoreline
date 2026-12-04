import importlib.util
from pathlib import Path
from pxr import Usd,UsdGeom
spec=importlib.util.spec_from_file_location('x','past_timeline_fog_swans_birds.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.SWAN=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\assets\swan\past_swan.usdc');m.FLOW_HELPER=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\scripts\past_slow_ocean_and_white_flow_fog.py')
class Settings:
 def __init__(self):self.d={}
 def get(self,k):return self.d.get(k)
 def set(self,k,v):self.d[k]=v
 def destroy_item(self,k):self.d.pop(k,None)
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\SanFrancisco_Past.usd');st=Settings()
orig=[str(p.GetPath()) for p in s.GetPrimAtPath('/World').GetChildren()];tint=s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader').GetAttribute('inputs:water_tint').Get();m.apply(s,st)
assert s.GetEndTimeCode()>=400 and [str(p.GetPath()) for p in s.GetPrimAtPath('/World').GetChildren()]==orig
assert tint==s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader').GetAttribute('inputs:water_tint').Get()
for i in range(1,3):
 p=s.GetPrimAtPath(m.ROOT+'/Swan_%d'%i);a=p.GetAttribute('xformOp:translate');assert a.Get(0)!=a.Get(100);b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange();print('SWAN',i,b);assert not b.IsEmpty()
 yaw=p.GetAttribute('xformOp:rotateY');angles=[yaw.Get(t) for t in yaw.GetTimeSamples()];assert all(abs(x-y)<180 for x,y in zip(angles,angles[1:]))
for i in range(1,5):
 p=s.GetPrimAtPath(m.ROOT+'/Gull_%d'%i);assert p.GetAttribute('xformOp:translate').Get(0)!=p.GetAttribute('xformOp:translate').Get(100);assert s.GetPrimAtPath(str(p.GetPath())+'/Wing_Left').GetAttribute('xformOp:rotateX:flight').GetTimeSamples()
assert s.GetPrimAtPath(m.FLOW+'/flowRender/rayMarch/cloud').GetAttribute('densityMultiplier').Get()>.3
assert s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader').GetAttribute('inputs:level_progressive_v_motion').GetTimeSamples()[-1]==400
m.apply(s,st);print('PASS: timeline, water, Flow system, swan gliding, flying/flapping gulls')
