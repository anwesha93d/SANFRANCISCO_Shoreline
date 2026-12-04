import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
import install_waterfront_pedestrians as a
for sex in ('male','female'):
 src=Usd.Stage.Open(str(a.ASSETS[sex]));skels=[p for p in src.Traverse() if p.IsA(UsdSkel.Skeleton)]
 skel=UsdSkel.Skeleton(skels[0]);joints=skel.GetJointsAttr().Get();rest=skel.GetRestTransformsAttr().Get()
 print('SEX',sex,'JOINTS',len(joints),'REST',len(rest),flush=True)
 for i,n in enumerate(joints):
  if any(x in str(n).lower() for x in ('thigh','calf','foot','toe','pelvis','upperarm','hand')): print(i,str(n),flush=True)
print('PASS SKELETON INVENTORY',flush=True)
