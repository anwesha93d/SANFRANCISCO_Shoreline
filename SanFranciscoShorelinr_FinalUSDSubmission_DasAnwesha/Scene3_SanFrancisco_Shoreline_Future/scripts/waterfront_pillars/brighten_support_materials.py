import hashlib
import shutil
import sys
from pathlib import Path

sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

folder = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
source = folder / 'Waterfront_Reference_Models_SmoothWiderPillars.usdc'
dest = folder / 'Waterfront_Reference_Models_SilverSupports.usdc'
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
shutil.copyfile(source, dest)
stage = Usd.Stage.Open(str(dest))

def make_steel(name, color, metallic, roughness):
    mat = UsdShade.Material.Define(stage, '/root/_materials/' + name)
    shader = UsdShade.Shader.Define(stage, '/root/_materials/' + name + '/Shader')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic', Sdf.ValueTypeNames.Float).Set(metallic)
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput('opacity', Sdf.ValueTypeNames.Float).Set(1.0)
    shader.CreateOutput('surface', Sdf.ValueTypeNames.Token)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
    return mat

bright = make_steel('Support_Satin_Silver', (0.72, 0.76, 0.80), 0.5, 0.28)
trim = make_steel('Support_Silver_Trim', (0.46, 0.51, 0.56), 0.5, 0.31)
prefixes = ('FIXED_steel_guide_column', 'FIXED_column_detail_ring', 'MOVING_column_sleeve', 'MOVING_upper_collar', 'MOVING_lower_collar')
counts = dict.fromkeys(prefixes, 0)
for prim in list(stage.Traverse()):
    name = prim.GetName()
    prefix = next((x for x in prefixes if name == x or name.startswith(x + '_')), None)
    if not prefix:
        continue
    mesh = [c for c in prim.GetChildren() if c.IsA(UsdGeom.Mesh)]
    assert len(mesh) == 1
    mat = bright if prefix in ('FIXED_steel_guide_column', 'MOVING_column_sleeve') else trim
    assert UsdShade.MaterialBindingAPI.Apply(mesh[0]).Bind(mat)
    counts[prefix] += 1
assert counts == {'FIXED_steel_guide_column': 4, 'FIXED_column_detail_ring': 12, 'MOVING_column_sleeve': 4, 'MOVING_upper_collar': 4, 'MOVING_lower_collar': 4}
assert stage.GetRootLayer().Save()
assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash

check = Usd.Stage.Open(str(dest))
for p in check.Traverse():
    prefix = next((x for x in prefixes if p.GetName() == x or p.GetName().startswith(x + '_')), None)
    if prefix:
        child = [c for c in p.GetChildren() if c.IsA(UsdGeom.Mesh)][0]
        material, _ = UsdShade.MaterialBindingAPI(child).ComputeBoundMaterial()
        expected = 'Support_Satin_Silver' if prefix in ('FIXED_steel_guide_column', 'MOVING_column_sleeve') else 'Support_Silver_Trim'
        assert material.GetPath().pathString == '/root/_materials/' + expected
print('SILVER_SUPPORTS_SUCCESS', dest, 'counts', counts, 'original_hash', source_hash)
