import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import shoreline_flow_fog_candidate_20261126 as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
preset=r'C:\Users\anwes\AppData\Local\ov\data\Kit\My USD Composer\0.1\exts\3\omni.flowusd-110.0.4+110.0.0.wx64.r.cp312.u7f4\data\presets\Fire\Fire.usda'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
for p in ('/World/Golden_Gate_Bridge_Connected','/SanFrancisco_City_Backdrop'):s.Load(Sdf.Path(p))
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
settings=Settings();root=s.GetRootLayer();before=root.ExportToString()
m.apply(s,settings,preset)
emitters=[s.GetPrimAtPath(m.ROOT.AppendChild('Bank_%02d'%i)) for i in range(5)]
assert all(p and p.GetTypeName()=='FlowEmitterSphere' for p in emitters)
assert len({p.GetAttribute('layer').Get() for p in emitters})==1
assert all(p.GetAttribute('smoke').Get()>0 and p.GetAttribute('fuel').Get()==0 and p.GetAttribute('velocity').Get()[2]>0 for p in emitters)
assert s.GetPrimAtPath(m.ROOT.AppendPath('flowSimulate/advection')).GetAttribute('combustionEnabled').Get()==False
assert s.GetPrimAtPath(m.ROOT.AppendPath('flowRender/rayMarch/cloud')).GetAttribute('enableCloudMode').Get()==True
assert settings.get('/rtx/flow/enabled')==True and not settings.get('/rtx/fog/enabled')
print('PASS Flow prims, emission, layer isolation and no global fog; simulation rendering not tested',flush=True)
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS restoration',flush=True)
