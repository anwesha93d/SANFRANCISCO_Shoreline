"""Inspect selected fixture contact with the animated deck, without edits."""
import omni.usd
import omni.timeline
from pxr import Usd, UsdGeom

ctx = omni.usd.get_context()
stage = ctx.get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
selected = ctx.get_selection().get_selected_prim_paths()
if len(selected) != 1:
    raise RuntimeError('Select one visible problem lamp in the viewport first.')
path = selected[0]
prim = stage.GetPrimAtPath(path)
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving')
if not prim or not deck:
    raise RuntimeError('Selected object or platform paving is unavailable.')

def interval(p, frame):
    b = UsdGeom.BBoxCache(Usd.TimeCode(frame), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty(): return None
    return tuple(round(v, 2) for v in (b.GetMin()[1], b.GetMax()[1]))

print('SELECTED:', path)
print('TIMELINE seconds:', round(omni.timeline.get_timeline_interface().get_current_time(), 3))
for f in (0, 200, 483, 700):
    print('FRAME', f, 'selected Y bounds:', interval(prim, f), 'paving Y bounds:', interval(deck, f))
while prim and prim.GetPath().pathString != '/':
    attr = prim.GetAttribute('xformOp:translate')
    if attr:
        print('POSITION OWNER:', str(prim.GetPath()), '| samples:', attr.GetTimeSamples())
        for spec in attr.GetPropertyStack():
            layer = spec.layer
            kind = 'session' if layer == stage.GetSessionLayer() else ('root' if layer == stage.GetRootLayer() else layer.displayName)
            print('  LAYER:', kind, '| authored default:', spec.HasInfo('default'), '| sample count:', len(layer.ListTimeSamplesForPath(spec.path)))
    prim = prim.GetParent()
print('CHECK COMPLETE — no changes made.')
