"""Inspect composed lamp motion and mounting, without modifying the stage."""
import omni.usd
from pxr import Usd, UsdGeom

s = omni.usd.get_context().get_stage()
if not s:
    raise RuntimeError('Open the waterfront scene first.')
paths = ['/World/__TierPathLight' + suffix for suffix in ('', '_01', '_02', '_03', '_04', '_05')]
deck = s.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
if not deck:
    raise RuntimeError('Overlook deck is missing.')

def position(prim, t):
    return UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(prim).ExtractTranslation()

def range_y(prim, t):
    box = UsdGeom.BBoxCache(Usd.TimeCode(t), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]).ComputeWorldBound(prim).ComputeAlignedRange()
    return None if box.IsEmpty() else (round(box.GetMin()[1], 2), round(box.GetMax()[1], 2))

d0 = position(deck, 0)
d7 = position(deck, 700)
print('DECK world Y at 0 / 700:', round(d0[1], 3), round(d7[1], 3), 'delta:', round(d7[1]-d0[1], 3))
print('DECK world Y bounds at frame 0:', range_y(deck, 0))
for path in paths:
    p = s.GetPrimAtPath(path)
    if not p:
        print(path, 'NOT FOUND')
        continue
    attr = p.GetAttribute('xformOp:translate')
    p0, p7 = position(p, 0), position(p, 700)
    print('\nLAMP:', path)
    print('  world Y 0 / 700:', round(p0[1], 3), round(p7[1], 3), 'delta:', round(p7[1]-p0[1], 3))
    print('  world XYZ frame 0:', tuple(round(v, 2) for v in p0), 'bounds Y:', range_y(p, 0))
    print('  translate keys:', attr.GetTimeSamples() if attr else 'missing')
    if attr:
        for spec in attr.GetPropertyStack():
            print('  layer:', spec.layer.identifier, 'default:', spec.default, 'keys:', spec.layer.ListTimeSamplesForPath(spec.path))
print('\nINSPECTION COMPLETE: no changes made.')
