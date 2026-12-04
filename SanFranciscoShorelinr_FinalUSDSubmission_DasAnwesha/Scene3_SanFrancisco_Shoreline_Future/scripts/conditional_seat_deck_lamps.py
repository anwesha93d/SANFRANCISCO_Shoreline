"""Seat only verified, penetrating platform light bodies; no save is performed.

The known 3-TierPathLight Body has a ground-level base and no buried stake.
The walkway, deck, shore lights, and unrelated scene objects are untouched.
"""
import omni.usd
from pxr import Gf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first; no changes made.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Set the editable root layer as edit target; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-0.01) > 1e-8:
    raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
paving = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving')
if not paving or not UsdGeom.Imageable(paving):
    raise RuntimeError('The expected platform paving is unavailable; no changes made.')
times = [float(t) for t in range(0, 701, 100)]
paths = ['/World/__TierPathLight' + suffix for suffix in ('', '_01', '_02', '_03')]
purposes = [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]
data = []
for path in paths:
    p = stage.GetPrimAtPath(path)
    body = stage.GetPrimAtPath(path + '/Body')
    if not p or not body or not body.IsA(UsdGeom.Mesh) or not p.IsLoaded():
        raise RuntimeError('Expected loaded lamp Body missing: ' + path + '; no changes made.')
    payload = p.GetMetadata('payload')
    assets = list(payload.GetAppliedItems()) if payload else []
    if len(assets) != 1 or not assets[0].assetPath.replace('\\', '/').endswith('/3-TierPathLight.usd'):
        raise RuntimeError('Unexpected lamp asset: ' + path + '; no changes made.')
    attr = p.GetAttribute('xformOp:translate')
    order = p.GetAttribute('xformOpOrder').Get()
    stack = attr.GetPropertyStack() if attr else []
    if not attr or attr.GetTimeSamples() != times or not order or order[0] != 'xformOp:translate':
        raise RuntimeError('Lamp translation or keys differ: ' + path + '; no changes made.')
    if not stack or stack[0].layer != root:
        raise RuntimeError('A stronger layer controls ' + path + '; no changes made.')
    default = attr.Get(Usd.TimeCode.Default())
    values = [attr.Get(Usd.TimeCode(t)) for t in times]
    if default is None or any(v is None for v in values):
        raise RuntimeError('Cannot read lamp positions: ' + path + '; no changes made.')
    gaps = []
    parent_mats = []
    for t in times:
        cache = UsdGeom.BBoxCache(Usd.TimeCode(t), purposes)
        floor = cache.ComputeWorldBound(paving).ComputeAlignedRange()
        fixture = cache.ComputeWorldBound(body).ComputeAlignedRange()
        if floor.IsEmpty() or fixture.IsEmpty():
            raise RuntimeError('Cannot measure lamp or paving at %s: %s; no changes made.' % (t,path))
        height = fixture.GetMax()[1] - fixture.GetMin()[1]
        if not 10.0 <= height <= 250.0:
            raise RuntimeError('Unexpected lamp body size: ' + path + '; no changes made.')
        if not (floor.GetMin()[0] <= fixture.GetMidpoint()[0] <= floor.GetMax()[0] and floor.GetMin()[2] <= fixture.GetMidpoint()[2] <= floor.GetMax()[2]):
            raise RuntimeError('Lamp is outside the paving footprint: ' + path + '; no changes made.')
        gaps.append(fixture.GetMin()[1] - floor.GetMax()[1])
        matrix = UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p.GetParent())
        if abs(matrix.GetDeterminant()) < 1e-12:
            raise RuntimeError('Lamp parent transform is not invertible; no changes made.')
        parent_mats.append(matrix)
    offsets = [max(0.0, 0.2 - gap) if gap < -0.5 else 0.0 for gap in gaps]
    if max(offsets) > 40.0:
        raise RuntimeError('Unexpectedly deep penetration on ' + path + '; no changes made.')
    data.append((path, attr, default, values, gaps, offsets, parent_mats))

changed = [entry for entry in data if max(entry[5]) > 0]
for path, attr, default, values, gaps, offsets, parent_mats in data:
    print(path, 'Body clearance at frames 0/700:', round(gaps[0], 2), '/', round(gaps[-1], 2), 'cm')
if not changed:
    print('None of the four measured lamp bodies intersects the paving at the eight checked frames. No changes made.')
    print('Selected prims:', omni.usd.get_context().get_selection().get_selected_prim_paths())
else:
    written = []
    try:
        for path, attr, default, values, gaps, offsets, parent_mats in changed:
            def shifted(value, matrix, amount):
                delta = matrix.GetInverse().TransformDir(Gf.Vec3d(0, amount, 0))
                return type(value)(*(value[i] + delta[i] for i in range(3)))
            written.append((attr, default, values))
            if not attr.Set(shifted(default, parent_mats[0], offsets[0])):
                raise RuntimeError('Cannot update default position: ' + path)
            for t, value, offset, matrix in zip(times, values, offsets, parent_mats):
                if not attr.Set(shifted(value, matrix, offset), Usd.TimeCode(t)):
                    raise RuntimeError('Cannot update %s at frame %s' % (path,t))
        for path, attr, default, values, gaps, offsets, parent_mats in changed:
            body = stage.GetPrimAtPath(path + '/Body')
            for t in times:
                cache = UsdGeom.BBoxCache(Usd.TimeCode(t), purposes)
                b = cache.ComputeWorldBound(body).ComputeAlignedRange()
                f = cache.ComputeWorldBound(paving).ComputeAlignedRange()
                if b.IsEmpty() or f.IsEmpty() or b.GetMin()[1] < f.GetMax()[1] - 0.51:
                    raise RuntimeError('Post-check found an intersecting body: ' + path)
    except Exception:
        for attr, default, values in reversed(written):
            attr.Set(default, Usd.TimeCode.Default())
            for t, value in zip(times, values):
                attr.Set(value, Usd.TimeCode(t))
        print('Update failed; prior lamp positions restored.')
        raise
    print('Raised', len(changed), 'penetrating lamp(s), preserving their timeline samples. Scene not saved.')
