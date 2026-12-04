import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
s=Usd.Stage.Open('people_assets/WalkForward_nvidia.usd')
print('STAGE',s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
for p in s.Traverse():
 if p.IsA(UsdSkel.Animation):
  a=UsdSkel.Animation(p); print('ANIMATION',p.GetPath()); print('JOINTS',list(a.GetJointsAttr().Get()))
  for x in ('rotations','translations','scales'):
   attr=p.GetAttribute(x); t=attr.GetTimeSamples(); print(x, len(t), t[:1],t[-1:])
 elif p.IsA(UsdSkel.Skeleton): print('SKELETON',p.GetPath())
