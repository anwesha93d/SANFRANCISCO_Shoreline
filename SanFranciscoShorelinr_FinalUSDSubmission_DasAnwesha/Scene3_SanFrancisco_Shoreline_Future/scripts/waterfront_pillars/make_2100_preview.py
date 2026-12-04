import shutil
import sys
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.insert(0, r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
from pxr import Usd
from overlook_animation_core import category, EXPECTED

folder = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
source = folder / 'Waterfront_Reference_Models_Telescoping.usdc'
dest = folder / 'INTERNAL_2100_Pose_For_Preview.usdc'
shutil.copyfile(source, dest)
stage = Usd.Stage.Open(str(dest))
count = 0
for prim in stage.GetPrimAtPath('/root').GetChildren():
    if category(prim.GetName()):
        a = prim.GetAttribute('xformOp:translate')
        v = a.Get()
        a.Set(type(v)(v[0],v[1],v[2]+1.34112))
        count += 1
assert count == sum(EXPECTED.values())
stage.GetRootLayer().Save()
print('POSE_PREVIEW_READY',dest,count)
