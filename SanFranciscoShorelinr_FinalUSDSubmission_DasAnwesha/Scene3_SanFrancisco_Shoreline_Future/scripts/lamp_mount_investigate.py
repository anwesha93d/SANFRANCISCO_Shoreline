import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
for suffix in ('','_01','_02','_03','_04','_05'):
 p=s.GetPrimAtPath('/World/__TierPathLight'+suffix)
 if not p: continue
 print('LAMP',p.GetPath())
 print('ref:',p.GetMetadata('references'))
 print('payload:',p.GetMetadata('payload'))
 for a in p.GetAttributes():
  if a.GetName().startswith('xformOp'): print(a.GetName(),a.Get(0))
 print('children:',[str(c.GetPath()) for c in p.GetChildren()])
