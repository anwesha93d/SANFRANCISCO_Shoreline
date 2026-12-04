import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
from pathlib import Path
r=Path(__file__).resolve().parent/'nvidia_characters'/'Assets'/'Characters'/'Reallusion'/'ActorCore'
for name,asset in [('male','Party_M_0001/party-m-0001.usd'),('female','Business_F_0002/business-f-0002.usd')]:
 s=Usd.Stage.Open(str(r/asset)); print('\n',name,UsdSkel, s.GetTimeCodesPerSecond())
 for p in s.Traverse():
  if p.IsA(UsdSkel.Skeleton):
   a=UsdSkel.Skeleton(p); print('SKELETON',p.GetPath()); print('JOINTS',list(a.GetJointsAttr().Get()))
  elif p.IsA(UsdSkel.Animation):
   a=UsdSkel.Animation(p); print('ANIMATION',p.GetPath()); print('JOINTS',list(a.GetJointsAttr().Get()))
