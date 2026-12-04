import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p, Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models')); s.Load(Sdf.Path('/World/Golden_Gate_Bridge_Connected')); s.Load(Sdf.Path('/SeaLevelDisplay_Installed'))
r=s.GetRootLayer(); paths=[]
r.Traverse('/',lambda x:paths.append(x) if r.ListTimeSamplesForPath(x) else None)
from collections import Counter
c=Counter()
for p in paths:
 ts=r.ListTimeSamplesForPath(p); c[(str(p).split('/')[1],str(p).split('.')[-1],str(ts[:5]),len(ts))]+=1
for k,v in c.items(): print(v,k)
prim=s.GetPrimAtPath('/SeaLevelDisplay_Installed');print('REF',prim.GetMetadata('references'))
print('END',s.GetEndTimeCode(),'COUNT',len(paths))
