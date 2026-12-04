import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
from pathlib import Path
base=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts\research_scientist_assets')
for name in ('male/Motion/mobile_stand_m.usd','female/Motion/corridor_idle-b_f.usd','male/party-m-0001.usd','female/business-f-0002.usd'):
 s=Usd.Stage.Open(str(base/name));print('STAGE',name,s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond(),flush=True)
 for p in s.Traverse():
  if p.IsA(UsdSkel.Animation):
   a=UsdSkel.Animation(p);print('ANIMATION',p.GetPath(),'joints',len(a.GetJointsAttr().Get() or []),'rot samples',len(a.GetRotationsAttr().GetTimeSamples()),a.GetRotationsAttr().GetTimeSamples()[:5],flush=True)
  if p.IsA(UsdSkel.Skeleton):print('SKELETON',p.GetPath(),'joints',len(UsdSkel.Skeleton(p).GetJointsAttr().Get() or []),flush=True)
print('PACKAGED_MOTION_INSPECTED',flush=True)
