import sys,types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected').Load()
before=s.GetRootLayer().ExportToString()
omni=types.ModuleType('omni');usd=types.ModuleType('omni.usd');usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:s);omni.usd=usd
sys.modules['omni']=omni;sys.modules['omni.usd']=usd
script=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_concept_bridge_levers.py'
code=open(script,encoding='utf8').read()
needle='    for t,want in ((0,0.),(660,39.9288),(1400,134.112),(1520,134.112)):'
assert needle in code
code=code.replace(needle,'    raise RuntimeError("injected rollback test")\n'+needle)
try:
 exec(compile(code,script,'exec'),{'__name__':'__main__'})
 raise AssertionError('Expected failure')
except RuntimeError as e:
 assert 'injected rollback test' in str(e)
after=s.GetRootLayer().ExportToString()
assert before==after,'Root layer differs after rollback'
print('PASS exact root-layer rollback after bridge keys and concept geometry were created')
