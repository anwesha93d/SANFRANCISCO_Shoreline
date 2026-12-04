import sys, types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
s.SetEditTarget(s.GetSessionLayer())
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\lamp_TierPathLight_source.usd'.replace('\\','/')
for suffix in ('','_01','_02','_03'):
 s.GetPrimAtPath('/World/__TierPathLight'+suffix).GetPayloads().SetPayloads([Sdf.Payload(path)])
usd=types.ModuleType('omni.usd'); usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:s)
omni=types.ModuleType('omni'); omni.usd=usd
sys.modules['omni']=omni; sys.modules['omni.usd']=usd
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\inspect_lamp_body_vs_paving.py'
exec(compile(open(p,encoding='utf8').read(),p,'exec'))
