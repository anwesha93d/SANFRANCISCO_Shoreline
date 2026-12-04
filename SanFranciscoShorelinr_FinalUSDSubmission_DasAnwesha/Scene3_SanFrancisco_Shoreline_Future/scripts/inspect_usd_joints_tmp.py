import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
paths = [r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd',r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd']
for path in paths:
 s=Usd.Stage.Open(path)
 print('\nSOURCE',path)
 for p in s.Traverse():
  if p.GetTypeName()=='Skeleton': print('SKELETON',p.GetPath(),'JOINTS',p.GetAttribute('joints').Get())
  if p.GetTypeName()=='SkelAnimation': print('ANIM',p.GetPath(),'JOINTS',p.GetAttribute('joints').Get())
