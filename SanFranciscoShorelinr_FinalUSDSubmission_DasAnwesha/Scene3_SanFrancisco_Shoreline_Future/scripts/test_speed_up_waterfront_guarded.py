import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
import speed_up_waterfront_guarded as fast
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for x in ('/World/Waterfront_Reference_Models','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/Person_Promenade_Test'): s.Load(Sdf.Path(x))
r=s.GetRootLayer(); before=r.ExportToString(); plan=fast.preflight(s);print('entries',len(plan['entries']),'display',len(plan['display']))
fast.apply(s,plan)
fast.rollback(s,plan)
assert r.ExportToString()==before
print('PASS exact restoration')
