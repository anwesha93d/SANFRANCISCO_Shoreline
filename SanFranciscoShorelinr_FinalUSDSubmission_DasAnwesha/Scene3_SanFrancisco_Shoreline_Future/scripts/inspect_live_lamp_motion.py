"""Read-only: compare the live world-space positions of lamps and the deck."""
import omni.usd
from pxr import Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
if not deck:
    raise RuntimeError('Overlook deck not found.')
times = (0, 382, 700)
def origin(prim, frame):
    return UsdGeom.XformCache(Usd.TimeCode(frame)).GetLocalToWorldTransform(prim).ExtractTranslation()
deck_y = [origin(deck, t)[1] for t in times]
print('READ-ONLY LAMP CHECK (frames 0, 382, 700)')
print('DECK world Y:', [round(y, 3) for y in deck_y])
for suffix in ('', '_01', '_02', '_03'):
    prim = stage.GetPrimAtPath('/World/__TierPathLight' + suffix)
    if not prim:
        print('LAMP', suffix or 'base', 'NOT FOUND')
        continue
    attr = prim.GetAttribute('xformOp:translate')
    y = [origin(prim, t)[1] for t in times]
    rel = [round(y[i]-deck_y[i], 3) for i in range(3)]
    print('LAMP', suffix or 'base', 'world Y:', [round(v, 3) for v in y], 'relative Y:', rel)
    print('  position samples:', attr.GetTimeSamples() if attr else 'missing')
    if attr:
        for spec in attr.GetPropertyStack():
            layer = spec.layer
            kind = 'session' if layer == stage.GetSessionLayer() else ('root' if layer == stage.GetRootLayer() else layer.displayName)
            print('  layer:', kind, 'default:', spec.HasInfo('default'), 'samples:', len(layer.ListTimeSamplesForPath(spec.path)))
    print('  transform order:', prim.GetAttribute('xformOpOrder').Get() if prim.GetAttribute('xformOpOrder') else 'missing')
print('CHECK COMPLETE: no scene changes made.')
