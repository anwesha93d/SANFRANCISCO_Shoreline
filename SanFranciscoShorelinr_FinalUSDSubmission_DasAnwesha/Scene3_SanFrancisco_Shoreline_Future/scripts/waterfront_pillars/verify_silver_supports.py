import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, UsdShade

folder = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars'
old = Usd.Stage.Open(folder + '\\Waterfront_Reference_Models_SmoothWiderPillars.usdc')
new = Usd.Stage.Open(folder + '\\Waterfront_Reference_Models_SilverSupports.usdc')
prefixes = ('FIXED_steel_guide_column', 'FIXED_column_detail_ring', 'MOVING_column_sleeve', 'MOVING_upper_collar', 'MOVING_lower_collar')
is_support = lambda p: any(p.GetName() == x or p.GetName().startswith(x + '_') for x in prefixes)
geometry = 0
bindings_changed = []
for p in old.Traverse():
    q = new.GetPrimAtPath(p.GetPath())
    assert q and q.GetTypeName() == p.GetTypeName(), str(p.GetPath())
    for attr in p.GetAuthoredAttributes():
        assert str(attr.Get()) == str(q.GetAttribute(attr.GetName()).Get()), str(attr.GetPath())
    for rel in p.GetAuthoredRelationships():
        before, after = rel.GetTargets(), q.GetRelationship(rel.GetName()).GetTargets()
        if before != after:
            assert p.IsA(UsdGeom.Mesh) and is_support(p.GetParent()) and rel.GetName() == 'material:binding', str(rel.GetPath())
            bindings_changed.append(str(rel.GetPath()))
    if p.IsA(UsdGeom.Mesh):
        geometry += 1
assert len(bindings_changed) == 28
assert UsdGeom.GetStageUpAxis(old) == UsdGeom.GetStageUpAxis(new) == 'Z'
assert UsdGeom.GetStageMetersPerUnit(old) == UsdGeom.GetStageMetersPerUnit(new) == 1.0
print('SILVER_AUDIT_SUCCESS meshes', geometry, 'support_bindings', len(bindings_changed), 'other_original_attributes_and_relationships_unchanged')
