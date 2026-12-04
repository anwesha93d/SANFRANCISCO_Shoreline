"""Attach four existing deck lights to the moving deck without double motion.

Creates copies under the deck and deactivates (does not delete) the originals.
No files are saved. Run once on the working stage, then check the viewport.
"""
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront stage first.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Select the editable root layer; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage) - 0.01) > 1e-8:
    raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
deck_path = Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
group_path = deck_path.AppendChild('MountedDeckLights')
deck = stage.GetPrimAtPath(deck_path)
if not deck or stage.GetPrimAtPath(group_path):
    raise RuntimeError('Deck missing or mounted lights already exist; no changes made.')
times = [float(i) for i in range(0, 701, 100)]
deck_move = deck.GetAttribute('xformOp:translate')
if not deck_move or deck_move.GetTimeSamples() != times:
    raise RuntimeError('Expected moving deck keys missing; no changes made.')
deck_world = [UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(deck) for t in times]
if any(abs(m.GetDeterminant()) < 1e-12 for m in deck_world):
    raise RuntimeError('Deck transform cannot be inverted; no changes made.')
items = []
for suffix in ('', '_01', '_02', '_03'):
    path = Sdf.Path('/World/__TierPathLight' + suffix)
    p = stage.GetPrimAtPath(path)
    spec = root.GetPrimAtPath(path)
    if not p or not p.IsActive() or not p.IsLoaded() or not spec:
        raise RuntimeError('Expected loaded, active root-layer fixture missing: ' + str(path))
    payload = p.GetMetadata('payload')
    assets = list(payload.GetAppliedItems()) if payload else []
    if len(assets) != 1 or not assets[0].assetPath.replace('\\', '/').endswith('/3-TierPathLight.usd'):
        raise RuntimeError('Fixture asset does not match: ' + str(path))
    if not stage.GetPrimAtPath(path.AppendChild('Body')):
        raise RuntimeError('Fixture Body mesh missing: ' + str(path))
    a = p.GetAttribute('xformOp:translate')
    stack = a.GetPropertyStack() if a else []
    if not a or a.GetTimeSamples() != times or not stack or stack[0].layer != root:
        raise RuntimeError('Fixture animation differs or has a stronger override: ' + str(path))
    worlds = [UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p) for t in times]
    local = worlds[0] * deck_world[0].GetInverse()
    for i in range(len(times)):
        expected = local * deck_world[i]
        if any(abs(worlds[i][r][c] - expected[r][c]) > 0.001 for r in range(4) for c in range(4)):
            raise RuntimeError('Fixture position does not follow the deck: ' + str(path))
    items.append((path, spec, spec.HasInfo('active'), spec.GetInfo('active') if spec.HasInfo('active') else None, local, worlds))

try:
    UsdGeom.Xform.Define(stage, group_path)
    for path, spec, had_active, old_active, local, worlds in items:
        target = group_path.AppendChild(path.name)
        if not Sdf.CopySpec(root, path, root, target):
            raise RuntimeError('Could not copy fixture: ' + str(path))
        clone = stage.GetPrimAtPath(target)
        if not clone or not clone.IsLoaded() or not stage.GetPrimAtPath(target.AppendChild('Body')):
            raise RuntimeError('Copied fixture did not load: ' + str(target))
        xf = UsdGeom.Xformable(clone)
        op = xf.AddTransformOp(opSuffix='deckMount', precision=UsdGeom.XformOp.PrecisionDouble)
        if not op.Set(Gf.Matrix4d(local)):
            raise RuntimeError('Cannot set deck-relative fixture transform: ' + str(target))
        xf.SetXformOpOrder([op])
        for i, t in enumerate(times):
            actual = UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(clone)
            if any(abs(actual[r][c] - worlds[i][r][c]) > .001 for r in range(4) for c in range(4)):
                raise RuntimeError('Copied fixture does not match expected pose at frame %s: %s' % (t,target))
    for path, spec, had_active, old_active, local, worlds in items:
        old = stage.GetPrimAtPath(path)
        if not old.SetActive(False) or stage.GetPrimAtPath(path).IsActive():
            raise RuntimeError('Could not deactivate original fixture: ' + str(path))
except Exception:
    stage.RemovePrim(group_path)
    for path, spec, had_active, old_active, local, worlds in items:
        if had_active:
            spec.SetInfo('active', old_active)
        elif spec.HasInfo('active'):
            spec.ClearInfo('active')
    print('Mount update failed; originals restored and mounted copies removed.')
    raise

print('Four light copies mounted under the moving deck.')
print('Original lights were deactivated, not deleted. The scene is not saved.')
print('Check frames 0 and 700 in the viewport and during playback.')
