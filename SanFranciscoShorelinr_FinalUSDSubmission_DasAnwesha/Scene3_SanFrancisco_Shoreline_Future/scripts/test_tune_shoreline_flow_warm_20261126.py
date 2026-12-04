import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import shoreline_flow_fog_candidate_20261126 as base
import tune_shoreline_flow_warm_20261126 as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
preset=r'C:\Users\anwes\AppData\Local\ov\data\Kit\My USD Composer\0.1\exts\3\omni.flowusd-110.0.4+110.0.0.wx64.r.cp312.u7f4\data\presets\Fire\Fire.usda'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
for p in ('/World/Golden_Gate_Bridge_Connected','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill'):s.Load(Sdf.Path(p))
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
settings=Settings()
if not s.GetPrimAtPath(base.ROOT):base.apply(s,settings,preset)
settings.set('/rtx/flow/enabled',True)
layer=s.GetRootLayer();before=layer.ExportToString()
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');wkeys={t:water.Get(t) for t in (0,320,640,960,1240)}
oldcount=sum(1 for p in s.GetPrimAtPath(m.ROOT).GetChildren() if p.GetName().startswith('Bank_'))
lo,hi=m._visible_shore_range(s);m.apply(s,settings)
emitters=[p for p in s.GetPrimAtPath(m.ROOT).GetChildren() if p.GetName().startswith('Bank_')];assert len(emitters)>=oldcount and len(emitters)<=12
zs=[p.GetAttribute('position').Get()[2] for p in emitters];assert abs(min(zs)-lo)<.01 and abs(max(zs)-hi)<.01
for p in emitters:
 assert abs(p.GetAttribute('smoke').Get()-.34)<1e-5 and p.GetAttribute('velocity').Get()[2]==50
 assert p.GetAttribute('enabled').Get() and not p.GetAttribute('enabled').GetTimeSamples()
 assert p.GetAttribute('fuel').Get()==0
 assert p.GetAttribute('radius').Get()>=850
assert s.GetPrimAtPath(m.ROOT.AppendPath('flowSimulate')).GetAttribute('simulateWhenPaused').Get()
assert all(water.Get(t)==v for t,v in wkeys.items()) and not settings.get('/rtx/fog/enabled')
cloud=s.GetPrimAtPath(m.ROOT.AppendPath('flowRender/rayMarch/cloud'));assert cloud.GetAttribute('volumeBaseColor').Get()[0]>cloud.GetAttribute('volumeBaseColor').Get()[2]
try:m.apply(s,settings)
except RuntimeError:pass
else:raise AssertionError('Duplicate run should fail')
print('PASS screen coverage range, warm color, continuous emitters, water preserved, no global fog, duplicate guard; visual and live simulation not tested',flush=True)
assert layer.ImportFromString(before) and layer.ExportToString()==before
print('PASS exact restoration',flush=True)
# A late injected failure must restore all original stage opinions.
old=m._set
def failing(stage,path,name,value):
 if name=='volumeBaseColor':raise RuntimeError('injected failure')
 return old(stage,path,name,value)
m._set=failing
try:m.apply(s,settings)
except RuntimeError as e:assert 'injected failure' in str(e)
else:raise AssertionError('Expected injected failure')
assert layer.ExportToString()==before
print('PASS transactional rollback on late failure',flush=True)
