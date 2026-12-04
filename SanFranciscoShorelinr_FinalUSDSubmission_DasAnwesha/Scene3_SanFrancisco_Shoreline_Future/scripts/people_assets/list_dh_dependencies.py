import os,sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import UsdUtils,Sdf
key='d63572fc-0690-11ef-ad97-b04f13dd02fd'
f=os.path.join('people_assets','isaac','DH_Characters',key,key+'.usd')
_,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(f))
tex=[str(x).replace('\\','/') for x in unresolved if '/DH_Characters/' in str(x).replace('\\','/')]
print('Texture dependencies:',len(tex))
for x in tex:print(x.split('/DH_Characters/',1)[-1])
