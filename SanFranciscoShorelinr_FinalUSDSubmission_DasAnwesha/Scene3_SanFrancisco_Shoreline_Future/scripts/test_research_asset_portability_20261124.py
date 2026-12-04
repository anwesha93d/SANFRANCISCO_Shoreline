import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import UsdUtils,Sdf
import research_scientists_deck_20261124 as m
root=m.PACKAGE.resolve()
for sex,path in m.ASSETS.items():
 layers,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(path)))
 assert not unresolved,unresolved
 for layer in layers:
  real=Path(layer.realPath).resolve()
  assert real.is_relative_to(root),(sex,real)
 for asset in assets:
  p=Path(str(asset))
  if p.is_absolute():assert p.resolve().is_relative_to(root),(sex,p)
 print('PASS local researcher package',sex,'layers',len(layers),'textures/assets',len(assets),flush=True)
