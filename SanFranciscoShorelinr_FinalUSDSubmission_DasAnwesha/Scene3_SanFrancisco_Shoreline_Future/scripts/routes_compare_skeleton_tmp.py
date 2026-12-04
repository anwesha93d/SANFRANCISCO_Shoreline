import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel
a=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
b=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_export.usdc'
for f in (a,b):
 s=Usd.Stage.Open(f); print('FILE',f,'UP',UsdGeom.GetStageUpAxis(s),'SCALE',UsdGeom.GetStageMetersPerUnit(s))
 for p in s.Traverse():
  if p.IsA(UsdSkel.Skeleton):
   sk=UsdSkel.Skeleton(p); j=sk.GetJointsAttr().Get(); mats=sk.GetRestTransformsAttr().Get(); print('SKELETON',p.GetPath(),'joints',len(j))
   for i in range(min(9,len(j))): print('JOINT',i,j[i],'REST',str(mats[i]))
  if p.IsA(UsdSkel.Animation):
   x=UsdSkel.Animation(p); print('ANIM',p.GetPath(),'JOINTS',list(x.GetJointsAttr().Get())[:9]); print('ROT',str(x.GetRotationsAttr().Get(1)[:5]))
