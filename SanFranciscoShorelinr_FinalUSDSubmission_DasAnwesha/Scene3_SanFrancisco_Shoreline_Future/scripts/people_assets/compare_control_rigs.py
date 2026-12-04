import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel
sources=[('source','people_assets/HumanMotionLibrary_index.usd'),('male','people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Party_M_0001/party-m-0001.usd'),('female','people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Business_F_0002/business-f-0002.usd')]
for label,asset in sources:
 s=Usd.Stage.Open(asset,Usd.Stage.LoadNone)
 for p in s.Traverse():
  if p.IsA(UsdSkel.Skeleton):
   print(label, p.GetPath(), 'APIs',p.GetAppliedSchemas())
   for a in p.GetAttributes():
    if 'controlRig' in a.GetName():
     value=a.Get(); print(a.GetName(), str(value)[:500])
