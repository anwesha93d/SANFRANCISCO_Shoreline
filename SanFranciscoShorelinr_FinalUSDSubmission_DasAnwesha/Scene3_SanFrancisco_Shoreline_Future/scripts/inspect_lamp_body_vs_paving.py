"""Compare the visible Body mesh of four deck lamps to moving paving; read-only."""
import omni.usd
from pxr import Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
paving = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving')
if not paving:
    raise RuntimeError('Overlook paving not found.')
times = (0, 483, 700)
def bounds_y(prim, t):
    cache = UsdGeom.BBoxCache(Usd.TimeCode(t), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy], useExtentsHint=False)
    b = cache.ComputeWorldBound(prim).ComputeAlignedRange()
    return None if b.IsEmpty() else (b.GetMin()[1], b.GetMax()[1])
floor = [bounds_y(paving, t) for t in times]
if any(b is None for b in floor):
    raise RuntimeError('Cannot measure paving geometry; no changes made.')
print('LAMP BODY CHECK: frames', times)
print('PAVING TOP Y:', [round(b[1], 2) for b in floor])
for suffix in ('', '_01', '_02', '_03'):
    path = '/World/__TierPathLight' + suffix
    lamp = stage.GetPrimAtPath(path)
    body = stage.GetPrimAtPath(path + '/Body')
    if not lamp or not body:
        print('LAMP', suffix or 'base', 'BODY NOT LOADED')
        continue
    bounds = [bounds_y(body, t) for t in times]
    if any(b is None for b in bounds):
        print('LAMP', suffix or 'base', 'BODY BOUNDS EMPTY')
        continue
    gaps = [round(bounds[i][0] - floor[i][1], 2) for i in range(3)]
    heights = [round(b[1]-b[0], 2) for b in bounds]
    print('LAMP', suffix or 'base', '| body base above paving:', gaps, '| body heights:', heights)
print('Negative gap means the Body bottom is below the paving surface.')
print('CHECK COMPLETE — no scene changes made.')
