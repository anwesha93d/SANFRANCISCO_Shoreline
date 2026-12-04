import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in s.Traverse():
 if any(n in p.GetName() for n in ('Golden_Chain','Gray_Birch','Hydrangea','Common_Apple','Fraxinus')):
  print(p.GetPath(), 'payload',p.GetMetadata('payload'),'refs',p.GetMetadata('references'))
