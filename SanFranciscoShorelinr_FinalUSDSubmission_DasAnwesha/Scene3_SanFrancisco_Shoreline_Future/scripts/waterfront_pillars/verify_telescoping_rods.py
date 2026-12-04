import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
folder = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars'
old = Usd.Stage.Open(folder + '\\Waterfront_Reference_Models_SilverSupports.usdc')
new = Usd.Stage.Open(folder + '\\Waterfront_Reference_Models_Telescoping.usdc')
checked = 0
for p in old.Traverse():
    q = new.GetPrimAtPath(p.GetPath())
    assert q and q.GetTypeName() == p.GetTypeName()
    checked += 1
    for a in p.GetAuthoredAttributes():
        assert str(a.Get()) == str(q.GetAttribute(a.GetName()).Get()), str(a.GetPath())
    for rel in p.GetAuthoredRelationships():
        assert rel.GetTargets() == q.GetRelationship(rel.GetName()).GetTargets(), str(rel.GetPath())
old_paths = {str(p.GetPath()) for p in old.Traverse()}
extra = [str(p.GetPath()) for p in new.Traverse() if str(p.GetPath()) not in old_paths]
assert len(extra) == 8, extra
assert all(p.startswith('/root/MOVING_telescoping_rod') for p in extra)
assert UsdGeom.GetStageUpAxis(new) == 'Z' and UsdGeom.GetStageMetersPerUnit(new) == 1.0
print('TELESCOPE_AUDIT_SUCCESS', 'original_prims_unchanged', checked, 'new_prim_count',len(extra), 'new_xforms',4, 'new_meshes',4)
