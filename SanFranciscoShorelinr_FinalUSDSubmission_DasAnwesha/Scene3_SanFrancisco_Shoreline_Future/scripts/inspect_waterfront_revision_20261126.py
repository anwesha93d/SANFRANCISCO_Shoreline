import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift','/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models'):
 s.Load(Sdf.Path(p))
for p in ('/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift','/SeaLevelDisplay_Installed'):
 root=s.GetPrimAtPath(p)
 print('\nROOT',p,flush=True)
 for q in Usd.PrimRange(root):
  if q.GetPath().pathString.count('/')>p.count('/')+3:continue
  attrs=[]
  for a in q.GetAttributes():
   if a.GetName().startswith('xformOp:'):
    attrs.append((a.GetName(),str(a.Get(0)),a.GetTimeSamples()[:3],a.GetTimeSamples()[-3:]))
  print(q.GetPath(),q.GetTypeName(),attrs,flush=True)
print('INSPECTION_COMPLETE',flush=True)
