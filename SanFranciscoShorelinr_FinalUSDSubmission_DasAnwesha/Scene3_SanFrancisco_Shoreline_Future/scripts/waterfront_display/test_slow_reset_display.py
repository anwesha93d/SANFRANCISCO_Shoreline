"""Exercise display preflight, swap and exact rollback on an isolated stage."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from pxr import Sdf, Usd, UsdGeom

folder=Path(__file__).resolve().parent
spec=spec_from_file_location('slow_display',folder/'slow_reset_display.py')
m=module_from_spec(spec); spec.loader.exec_module(m)
s=Usd.Stage.CreateInMemory(); s.SetTimeCodesPerSecond(60)
root=UsdGeom.Xform.Define(s,m.PATH).GetPrim()
assert root.GetReferences().SetReferences([Sdf.Reference(m.OLD.replace('\\','/'))])
mount=UsdGeom.Xform.Define(s,m.PATH.AppendChild('DisplaySupportMounts')).GetPrim()
original=s.GetRootLayer().GetPrimAtPath(m.PATH).GetInfo('references')
plan=m.preflight_display(s)
m.apply_display(s,plan)
assert s.GetPrimAtPath(m.PATH.AppendChild('DisplaySupportMounts'))
assert list(root.GetMetadata('references').GetAppliedItems())[0].assetPath.endswith('Slow_Reset.usdc')
try:
    m.preflight_display(s)
    raise AssertionError('Repeat was accepted')
except RuntimeError:
    pass
m.restore_display(s,plan)
assert s.GetRootLayer().GetPrimAtPath(m.PATH).GetInfo('references')==original
assert m.preflight_display(s)

# A stronger user edit to an animated digit must stop the update.
s.SetEditTarget(s.GetSessionLayer())
digit=s.GetPrimAtPath(m.PATH.AppendChild('Year_0_a')).GetAttribute('visibility')
digit.Set('invisible')
s.SetEditTarget(s.GetRootLayer())
try:
    m.preflight_display(s)
    raise AssertionError('Stronger animated override was accepted')
except RuntimeError as exc:
    assert 'stronger' in str(exc).lower(), str(exc)
print('PASS: swap, preserved support, repeat guard, exact rollback, stronger-layer guard.')
