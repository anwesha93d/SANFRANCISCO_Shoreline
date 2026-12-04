import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom

old = Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\Waterfront_Reference_Models.usdc')
new = Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_SmoothWiderPillars.usdc')
prefixes = ('FIXED_steel_guide_column', 'FIXED_column_detail_ring', 'MOVING_column_sleeve', 'MOVING_upper_collar', 'MOVING_lower_collar')
target = lambda n: any(n == x or n.startswith(x + '_') for x in prefixes)
geometry = {'points', 'faceVertexCounts', 'faceVertexIndices', 'normals', 'primvars:st', 'primvars:st:indices'}
changed = []
prim_count = 0
for p in old.Traverse():
    q = new.GetPrimAtPath(p.GetPath())
    assert q and q.GetTypeName() == p.GetTypeName(), str(p.GetPath())
    prim_count += 1
    for attr in p.GetAuthoredAttributes():
        match = q.GetAttribute(attr.GetName())
        assert match, str(attr.GetPath())
        if str(attr.Get()) != str(match.Get()):
            parent = p.GetParent()
            allowed = (target(p.GetName()) and attr.GetName() == 'xformOp:scale') or (parent and target(parent.GetName()) and attr.GetName() in geometry)
            assert allowed, str(attr.GetPath())
            changed.append(str(attr.GetPath()))
    for rel in p.GetAuthoredRelationships():
        assert q.GetRelationship(rel.GetName()).GetTargets() == rel.GetTargets(), str(rel.GetPath())
    if p.IsA(UsdGeom.Mesh) and p.GetParent() and target(p.GetParent().GetName()):
        mesh = UsdGeom.Mesh(q)
        indices = mesh.GetFaceVertexIndicesAttr().Get()
        counts = mesh.GetFaceVertexCountsAttr().Get()
        valid, why = UsdGeom.Mesh.ValidateTopology(indices, counts, len(mesh.GetPointsAttr().Get()))
        assert valid, (str(q.GetPath()), why)
        assert p.GetAttribute('extent').Get() == q.GetAttribute('extent').Get()
print('AUDIT_SUCCESS prims', prim_count, 'changed_attributes', len(changed), 'root', new.GetDefaultPrim().GetPath(), 'meters', UsdGeom.GetStageMetersPerUnit(new), 'up', UsdGeom.GetStageUpAxis(new))
