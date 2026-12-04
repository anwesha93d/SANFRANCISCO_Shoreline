import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.insert(0, r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
from pxr import Sdf, Usd, UsdGeom
from overlook_animation_core import ROOT, EXPECTED, SAMPLES_CM, prepare, apply

scene_path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\WaterFront_Water_Test.usd'
asset = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_Telescoping.usdc'
layer = Sdf.Layer.CreateAnonymous('motion_test.usda')
layer.timeCodesPerSecond = 60
layer.framesPerSecond = 60
layer.subLayerPaths = [scene_path]
stage = Usd.Stage.Open(layer, Usd.Stage.LoadNone)
stage.SetEditTarget(layer)
root = stage.GetPrimAtPath(ROOT)
assert root.GetPayloads().SetPayloads([Sdf.Payload(asset)])
root.Load()
objs = prepare(stage)
print('INVENTORY', EXPECTED, 'moving_total', len(objs))
assert len(objs) == sum(EXPECTED.values())

def pos(prim, frame):
    return UsdGeom.XformCache(Usd.TimeCode(frame)).GetLocalToWorldTransform(prim).ExtractTranslation()
fixed_names = ('FIXED_steel_guide_column', 'FIXED_steel_guide_column_001', 'FIXED_column_detail_ring', 'FIXED_curved_promenade', 'SEPARATE_connection_deck', 'Connection_guardrail', 'Concept_hinge', 'Connection_end_plate')
fixed = [stage.GetPrimAtPath(ROOT + '/' + n) for n in fixed_names]
assert all(fixed)
before_moving = {str(p.GetPath()): pos(p, 0) for p, _, _ in objs}
before_fixed = {str(p.GetPath()): pos(p, 0) for p in fixed}
apply(stage, objs)
probe = stage.GetPrimAtPath(ROOT + '/MOVING_overlook_deck').GetAttribute('xformOp:translate')
print('DEBUG_PROBE', 'stage_tcps',stage.GetTimeCodesPerSecond(), 'root_tcps',stage.GetRootLayer().timeCodesPerSecond, 'session_tcps',stage.GetSessionLayer().timeCodesPerSecond, 'samples',probe.GetTimeSamples(), 'v0',probe.Get(0), 'v100',probe.Get(100), 'v700',probe.Get(700))
for frame, delta_cm in SAMPLES_CM:
    for prim, _, _ in objs:
        base = before_moving[str(prim.GetPath())]
        now = pos(prim, frame)
        assert abs(now[0]-base[0]) < 0.001 and abs(now[2]-base[2]) < 0.001, str(prim.GetPath())
        assert abs((now[1]-base[1])-delta_cm) < 0.001, (str(prim.GetPath()), frame, now, base)
    for prim in fixed:
        base = before_fixed[str(prim.GetPath())]
        now = pos(prim, frame)
        assert (now-base).GetLength() < 0.001, (str(prim.GetPath()), frame)
print('MOTION_TEST_SUCCESS moving', len(objs), 'samples', SAMPLES_CM, 'fixed_probes', len(fixed), 'edits', stage.GetRootLayer().identifier)
