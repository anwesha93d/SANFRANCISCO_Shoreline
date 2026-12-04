import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_export.usdc')
print('stage',s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
for p in s.Traverse():
 if p.GetTypeName()=='SkelAnimation':
  print('ANIM',p.GetPath())
  for n in ('joints','rotations','translations','scales'):
   a=p.GetAttribute(n);v=a.Get(1);print(n,'samples',a.GetTimeSamples()[:5], 'n',len(v) if v else None)
