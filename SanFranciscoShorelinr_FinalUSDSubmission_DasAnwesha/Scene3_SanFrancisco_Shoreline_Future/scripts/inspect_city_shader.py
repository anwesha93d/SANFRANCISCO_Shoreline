import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdShade
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\San_Francisco_California_USA.usdz'
s=Usd.Stage.Open(p)
for p in s.Traverse():
 if p.IsA(UsdShade.Shader):
  print('SHADER',p.GetPath())
  for a in p.GetAttributes(): print(' ',a.GetName(),str(a.Get()), 'connect',a.GetConnections())
