"""Stage portable copies of the existing local researcher assets and poses."""
import json,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import research_scientists_deck_20261124 as m
from pxr import UsdUtils,Sdf
root=Path(__file__).resolve().parent/'research_scientist_assets'
root.mkdir(exist_ok=True)
for sex in ('male','female'):
 dest=root/sex
 if not dest.exists():shutil.copytree(m.ASSETS[sex].parent,dest)
 pose=m._pose(sex)
 data={'joints':list(map(str,pose['joints'])),'translations':[list(v) for v in pose['translations']],
       'rotations':[[v.GetReal()]+list(v.GetImaginary()) for v in pose['rotations']],
       'scales':[list(v) for v in pose['scales']],'ground':pose['ground']}
 (root/(sex+'_pose.json')).write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
 asset=dest/m.ASSETS[sex].name
 layers,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(asset)))
 if unresolved:raise RuntimeError('Unresolved researcher asset files: '+str(unresolved))
 outside=[str(v) for v in assets if v and Path(str(v)).is_absolute() and not str(v).lower().startswith(str(root).lower())]
 if outside:raise RuntimeError('Researcher asset depends on files outside package: '+str(outside[:4]))
 print('PACKAGED',sex,'layers',len(layers),'assets',len(assets),flush=True)
print('PASS portable research assets and still-pose data',flush=True)
