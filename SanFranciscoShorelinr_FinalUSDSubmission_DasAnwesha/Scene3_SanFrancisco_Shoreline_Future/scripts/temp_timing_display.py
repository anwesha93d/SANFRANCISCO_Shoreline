import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd', Usd.Stage.LoadNone);s.Load(Sdf.Path('/SeaLevelDisplay_Installed'))
root=s.GetPrimAtPath('/SeaLevelDisplay_Installed'); bad=[]; n=0
for p in Usd.PrimRange(root):
 for a in p.GetAttributes():
  if a.GetTimeSamples():
   n+=1
   if a.Get(1400)!=a.Get(1460) or a.Get(1400)!=a.Get(1520): bad.append(str(a.GetPath()))
print(n,len(bad));print('\n'.join(bad[:20]))
