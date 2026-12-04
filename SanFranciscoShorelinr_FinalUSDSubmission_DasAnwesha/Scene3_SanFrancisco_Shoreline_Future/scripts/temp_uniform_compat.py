import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf,UsdUtils
from pathlib import Path
import install_waterfront_pedestrians as m
base=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore')
for sex,dir in [('male','Uniform_M_0001'),('female','Uniform_F_0001')]:
 f=base/dir/(dir.lower()+'.usd');s=Usd.Stage.Open(str(f));skels=[UsdSkel.Skeleton(p) for p in s.Traverse() if p.IsA(UsdSkel.Skeleton)];clip,joints=m._clip(sex)[1:3]
 print(sex, f, 'skels',len(skels), 'stage up and units',UsdGeom.GetStageUpAxis(s),UsdGeom.GetStageMetersPerUnit(s))
 for sk in skels:
  j=sk.GetJointsAttr().Get();print('joint count',len(j),'exact match',j==joints,'missing set',set(joints)-set(j),'added',set(j)-set(joints));print('skel',sk.GetPath())
 _,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(f)));print('assetcount',len(assets),'unresolved',unresolved)
 for p in s.Traverse():
  if p.IsA(UsdGeom.Mesh): print('mesh',p.GetPath())

