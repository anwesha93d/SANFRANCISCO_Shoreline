import importlib.util
from pxr import Usd
spec=importlib.util.spec_from_file_location('fix','past_slow_ocean_and_white_flow_fog.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Settings:
 def __init__(self):self.d={}
 def get(self,k):return self.d.get(k)
 def set(self,k,v):self.d[k]=v
 def destroy_item(self,k):self.d.pop(k,None)
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\SanFrancisco_Past.usd');sett=Settings()
world=s.GetPrimAtPath('/World');paths=[str(p.GetPath()) for p in world.GetChildren()];timeline=(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
o=s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader');tint=o.GetAttribute('inputs:water_tint').Get();m.apply(s,sett)
assert paths==[str(p.GetPath()) for p in world.GetChildren()]
assert timeline==(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
assert o.GetAttribute('inputs:water_tint').Get()==tint
motion=o.GetAttribute('inputs:level_progressive_v_motion');phase=o.GetAttribute('inputs:waves_phase')
assert max(abs(motion.Get(t)) for t in motion.GetTimeSamples())<=.026 and abs(motion.Get(0)-motion.Get(100))<1e-7
assert abs(o.GetAttribute('inputs:waves_strength').Get()-.20)<1e-5
for i in range(9):assert s.GetPrimAtPath(m.ROOT+'/Bank_%02d'%i).GetTypeName()=='FlowEmitterSphere'
cloud=s.GetPrimAtPath(m.ROOT+'/flowRender/rayMarch/cloud');print('CLOUD',cloud.GetAttribute('volumeBaseColor').Get(),cloud.GetAttribute('densityMultiplier').Get())
print('SIMULATION CELL',s.GetPrimAtPath(m.ROOT+'/flowSimulate').GetAttribute('densityCellSize').Get())
assert sett.get('/rtx/flow/enabled') is True
m.apply(s,sett);print('PASS: Flow authored, water slowed, tint, timing and existing assets preserved')
