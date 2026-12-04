"""Synchronize the four existing deck lamps to the animated water/overlook.

Run in the open Composer stage. This changes only the four named lamps and
does not save the stage. Shore lights are intentionally left stationary.
"""
import omni.usd
from pxr import Gf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first; no changes made.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Select the editable root layer; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
    raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
water = stage.GetPrimAtPath('/World/Water')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
move = water.GetAttribute('xformOp:translate') if water else None
times = list(range(0, 701, 100))
expected = [0.0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]
if not deck or not move or move.GetTimeSamples() != times:
    raise RuntimeError('The animated deck or expected eight water keys are missing; no changes made.')
base_water = move.Get(0)
start_deck = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(deck).ExtractTranslation()
parent = water.GetParent()
parent_matrix = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(parent)
if abs(parent_matrix.GetDeterminant()) < 1e-12:
    raise RuntimeError('Parent transform is not invertible; no changes made.')
for t, rise in zip(times, expected):
    value = move.Get(t)
    if value is None or abs(value[1] - base_water[1] - rise) > .001 or abs(value[0] - base_water[0]) > .001 or abs(value[2] - base_water[2]) > .001:
        raise RuntimeError('Water values are unexpected at frame %s; no changes made.' % t)
    cache = UsdGeom.XformCache(Usd.TimeCode(t))
    actual = cache.GetLocalToWorldTransform(deck).ExtractTranslation() - start_deck
    expected_world = parent_matrix.TransformDir(Gf.Vec3d(0, rise, 0))
    if any(abs(actual[i] - expected_world[i]) > .01 for i in range(3)):
        raise RuntimeError('Deck is not following water at frame %s; no changes made.' % t)
    if any(abs(cache.GetLocalToWorldTransform(parent)[i][j] - parent_matrix[i][j]) > 1e-6 for i in range(4) for j in range(4)):
        raise RuntimeError('World parent transforms vary with time; no changes made.')
paths = ['/World/__TierPathLight' + suffix for suffix in ('', '_01', '_02', '_03')]
lamp_data = []
for path in paths:
    lamp = stage.GetPrimAtPath(path)
    if not lamp or lamp.GetParent() != parent:
        raise RuntimeError('Expected deck lamp not found: ' + path + '; no changes made.')
    attr = lamp.GetAttribute('xformOp:translate')
    order = lamp.GetAttribute('xformOpOrder').Get()
    if not attr or not order or order[0] != 'xformOp:translate' or attr.GetTimeSamples():
        raise RuntimeError('Lamp transform differs or is already animated: ' + path + '; no changes made.')
    stack = attr.GetPropertyStack()
    if not stack or stack[0].layer != root:
        raise RuntimeError('A stronger layer controls lamp position: ' + path + '; no changes made.')
    pos = attr.Get(0)
    if pos is None:
        raise RuntimeError('Cannot read lamp position: ' + path + '; no changes made.')
    lamp_data.append((attr, pos))
written = []
try:
    for attr, pos in lamp_data:
        for t in times:
            delta = move.Get(t) - base_water
            value = type(pos)(*(pos[i] + delta[i] for i in range(3)))
            if not attr.Set(value, Usd.TimeCode(t)):
                raise RuntimeError('Could not animate ' + str(attr.GetPath()))
            written.append((attr, t))
except Exception:
    for attr, t in reversed(written):
        attr.ClearAtTime(Usd.TimeCode(t))
    raise
print('Animated four deck lamps to match the platform at frames', times)
print('Shore lamps remain fixed. The stage has not been saved.')
