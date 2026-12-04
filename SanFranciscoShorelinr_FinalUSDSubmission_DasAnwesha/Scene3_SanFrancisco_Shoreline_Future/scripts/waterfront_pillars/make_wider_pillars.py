import hashlib
import shutil
import sys
from pathlib import Path

sys.path.append(
    r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages'
)
from pxr import Gf, Usd, UsdGeom

source = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\Waterfront_Reference_Models.usdc')
destination = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_WiderPillars.usdc')
prefix_counts = {
    'FIXED_steel_guide_column': 4,
    'FIXED_column_detail_ring': 12,
    'MOVING_column_sleeve': 4,
    'MOVING_upper_collar': 4,
    'MOVING_lower_collar': 4,
}
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

original_hash = digest(source)
shutil.copyfile(source, destination)
stage = Usd.Stage.Open(str(destination))
assert stage and stage.GetDefaultPrim().GetPath().pathString == '/root'
assert UsdGeom.GetStageUpAxis(stage) == 'Z'
assert UsdGeom.GetStageMetersPerUnit(stage) == 1.0
counts = {k: 0 for k in prefix_counts}
for prim in stage.Traverse():
    name = prim.GetName()
    prefix = next((k for k in prefix_counts if name == k or name.startswith(k + '_')), None)
    if not prefix:
        continue
    assert prim.GetPath().GetParentPath().pathString == '/root'
    attrs = UsdGeom.Xformable(prim).GetOrderedXformOps()
    scale = next(op for op in attrs if op.GetOpName() == 'xformOp:scale')
    assert tuple(scale.Get()) == (1.0, 1.0, 1.0)
    scale.Set(Gf.Vec3f(1.3, 1.3, 1.0))
    counts[prefix] += 1
assert counts == prefix_counts, counts
assert stage.GetRootLayer().Save()
assert digest(source) == original_hash, 'Source asset changed unexpectedly.'

check = Usd.Stage.Open(str(destination))
for prefix, expected in prefix_counts.items():
    prims = [p for p in check.Traverse() if p.GetName() == prefix or p.GetName().startswith(prefix + '_')]
    assert len(prims) == expected
    for p in prims:
        value = p.GetAttribute('xformOp:scale').Get()
        assert abs(value[0]-1.3) < 1e-6 and abs(value[1]-1.3) < 1e-6 and value[2] == 1.0
print('WIDER_PILLARS_SUCCESS', str(destination), 'counts', counts, 'source_sha256', original_hash)
