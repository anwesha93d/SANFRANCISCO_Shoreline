import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in s.TraverseAll():
 if 'light' in p.GetName().lower() or 'lamp' in p.GetName().lower():
  a=p.GetAttribute('xformOp:translate'); print(p.GetPath(), 'pos', a.Get(0) if a else None,'keys',a.GetTimeSamples() if a else None,'payload',p.GetMetadata('payload'),'reference',p.GetMetadata('references'))
