import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd
import shoreline_flow_fog_candidate_20261126 as base
import tune_shoreline_flow_warm_20261126 as tune
import brighten_flow_fog_and_warm_start_20261126 as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
preset=r'C:\Users\anwes\AppData\Local\ov\data\Kit\My USD Composer\0.1\exts\3\omni.flowusd-110.0.4+110.0.0.wx64.r.cp312.u7f4\data\presets\Fire\Fire.usda'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill'):s.Load(Sdf.Path(p))
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
settings=Settings()
if not s.GetPrimAtPath(base.ROOT):base.apply(s,settings,preset)
settings.set('/rtx/flow/enabled',True)
if not s.GetPrimAtPath(tune.MARK):tune.apply(s,settings)
root=s.GetRootLayer();before=root.ExportToString();settings_before=dict(settings.v)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');oldwater={t:water.Get(t) for t in (0,320,640,960,1240)}
emitters=[p for p in s.GetPrimAtPath(m.ROOT).GetChildren() if p.GetName().startswith('Bank_')]
original=[(str(p.GetPath()),p.GetAttribute('position').Get(),p.GetAttribute('radius').Get(),p.GetAttribute('smoke').Get(),p.GetAttribute('velocity').Get()) for p in emitters]
m.apply(s,settings)
cloud=s.GetPrimAtPath(m.CLOUD);color=cloud.GetAttribute('volumeBaseColor').Get();ambient=cloud.GetAttribute('ambientColor').Get()
assert min(color)>.97 and max(color)-min(color)<.04 and min(ambient)>.85
assert s.GetPrimAtPath(m.SIM).GetAttribute('forceSimulate').Get() and s.GetPrimAtPath(m.SIM).GetAttribute('simulateWhenPaused').Get()
assert original==[(str(p.GetPath()),p.GetAttribute('position').Get(),p.GetAttribute('radius').Get(),p.GetAttribute('smoke').Get(),p.GetAttribute('velocity').Get()) for p in emitters]
assert all(water.Get(t)==v for t,v in oldwater.items()) and settings.v==settings_before
try:m.apply(s,settings)
except RuntimeError:pass
else:raise AssertionError('Duplicate run should fail')
print('PASS whiter Flow values, paused warm-up settings, unchanged emitters, unchanged water and global settings; rendering not tested',flush=True)
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS exact restoration',flush=True)
