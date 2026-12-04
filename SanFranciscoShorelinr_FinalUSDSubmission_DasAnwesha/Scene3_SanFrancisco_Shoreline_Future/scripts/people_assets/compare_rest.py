import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
from pathlib import Path
sources=[('motion','people_assets/HumanMotionLibrary_index.usd'),('male','people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Party_M_0001/party-m-0001.usd'),('female','people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Business_F_0002/business-f-0002.usd')]
for label,asset in sources:
 s=Usd.Stage.Open(asset,Usd.Stage.LoadNone)
 for p in s.Traverse():
  if p.IsA(UsdSkel.Skeleton):
   sk=UsdSkel.Skeleton(p); j=sk.GetJointsAttr().Get(); r=sk.GetRestTransformsAttr().Get()
   print(label, len(j))
   for n,m in zip(j,r):
    x=str(n).rsplit('/',1)[-1]
    if x in ('Root','Pelvis','Hip','RL_BoneRoot','L_UpLeg','L_Thigh','L_LoLeg','L_Calf','L_Ankle','L_Foot','R_UpLeg','R_Thigh','L_UpArm','L_Upperarm','R_UpArm','R_Upperarm'):
      q=m.ExtractRotationQuat(); print(x, tuple(round(z,3) for z in m.ExtractTranslation()),tuple(round(z,3) for z in (q.GetReal(),*q.GetImaginary())))
