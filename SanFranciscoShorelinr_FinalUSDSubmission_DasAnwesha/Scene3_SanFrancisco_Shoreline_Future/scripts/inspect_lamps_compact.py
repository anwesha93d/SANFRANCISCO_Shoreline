"""Read-only live check of the deck lights and their visible bounds."""
import omni.usd
from pxr import Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
if not deck:
    raise RuntimeError('Deck not found.')
def origin_y(prim, t):
    return UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(prim).ExtractTranslation()[1]
def bounds_y(prim, t):
    cache = UsdGeom.BBoxCache(Usd.TimeCode(t), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    box = cache.ComputeWorldBound(prim).ComputeAlignedRange()
    return None if box.IsEmpty() else (box.GetMin()[1], box.GetMax()[1])
deck_delta = origin_y(deck, 700) - origin_y(deck, 0)
print('DECK rise 0 to 700:', round(deck_delta, 2), 'cm')
for suffix in ('', '_01', '_02', '_03', '_04', '_05'):
    p = stage.GetPrimAtPath('/World/__TierPathLight' + suffix)
    if not p:
        print('LAMP', suffix or 'base', ': not found')
        continue
    a = p.GetAttribute('xformOp:translate')
    stack = a.GetPropertyStack() if a else []
    layer = stack[0].layer if stack else None
    top = 'session' if layer == stage.GetSessionLayer() else ('root' if layer == stage.GetRootLayer() else (layer.displayName if layer else 'none'))
    b0, b7 = bounds_y(p, 0), bounds_y(p, 700)
    bbox_delta = round(b7[0]-b0[0], 2) if b0 and b7 else 'unavailable'
    print('LAMP', suffix or 'base', '| origin rise:', round(origin_y(p,700)-origin_y(p,0), 2), '| visible bounds rise:', bbox_delta, '| key count:', len(a.GetTimeSamples()) if a else 0, '| strongest:', top)
print('CHECK COMPLETE — no scene changes made.')
