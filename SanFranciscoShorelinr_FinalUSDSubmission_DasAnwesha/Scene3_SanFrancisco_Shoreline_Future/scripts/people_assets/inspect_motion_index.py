import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf
layer=Sdf.Layer.FindOrOpen('people_assets/HumanMotionLibrary_index.usd')
print('LAYER',bool(layer))
text=layer.ExportToString()
for line in text.splitlines():
 if any(q in line.lower() for q in ('skeleton','bind','rest','walkforward')): print('INDEX',line[:220])
for ref in sorted(layer.GetExternalReferences()):
 print(ref)
