import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel,UsdUtils,Sdf,UsdGeom
from pathlib import Path
r=Path(__file__).resolve().parent/'isaac'
for item in ('DefaultHuman.usd',):
 f=r/item; layer=Sdf.Layer.FindOrOpen(str(f)); s=Usd.Stage.Open(str(f)); print('\nFILE',item,'range',s.GetStartTimeCode(),s.GetEndTimeCode(),'fps',s.GetTimeCodesPerSecond(),'up',UsdGeom.GetStageUpAxis(s),'meters',UsdGeom.GetStageMetersPerUnit(s));print('refs',layer.GetExternalReferences())
 for p in s.Traverse():
  if p.IsA(UsdSkel.Skeleton):
   a=UsdSkel.Skeleton(p); print('SKELETON',p.GetPath(),len(a.GetJointsAttr().Get())); print('JOINTS',list(a.GetJointsAttr().Get())[:12]); print('SOURCE',p.GetRelationship('skel:animationSource').GetTargets())
  if p.IsA(UsdSkel.Animation):
   a=UsdSkel.Animation(p); print('ANIM',p.GetPath(),len(a.GetJointsAttr().Get())); print('JOINTS',list(a.GetJointsAttr().Get())[:12]);print('times',a.GetRotationsAttr().GetTimeSamples()[:2],a.GetRotationsAttr().GetTimeSamples()[-2:])
 _,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(f))); print('ASSETS',len(assets),'UNRESOLVED',unresolved)
