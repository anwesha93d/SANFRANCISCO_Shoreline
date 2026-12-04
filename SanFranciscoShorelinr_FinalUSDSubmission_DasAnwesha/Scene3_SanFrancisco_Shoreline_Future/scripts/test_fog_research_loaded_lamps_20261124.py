"""Regression: simulate loaded, tall deck and bridge accessories in live stage.

The fixture meshes are authored in-memory only. They stand in for tall remote
payloads which fail to resolve in the offline test environment; they do not
replace a live Composer rendering or prove its exact unsaved state.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom
import preview_fog_research_watermeter_fixed_20261124 as combined

source = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s = Usd.Stage.Open(source, Usd.Stage.LoadNone)
for path in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):
    s.Load(Sdf.Path(path))

class View: pass
v = View()
p = s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c = UsdGeom.Camera(p).GetCamera(0)
c.transform = UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view = c.frustum.ComputeViewMatrix()
v.projection = c.frustum.ComputeProjectionMatrix()

deck = Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
fixture = UsdGeom.Cube.Define(s, deck.AppendChild('LoadedLampRegressionFixture'))
fixture.CreateSizeAttr(1.0)
fixture.AddTranslateOp().Set(Gf.Vec3d(0, 900, 0))
fixture.AddScaleOp().Set(Gf.Vec3f(25, 300, 25))
loaded_top = UsdGeom.BBoxCache(Usd.TimeCode(0), ['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(deck)).ComputeAlignedRange().GetMax()[1]
assert loaded_top > 500, loaded_top
print('SYNTHETIC_LOADED_FIXTURE deck combined top', loaded_top, flush=True)

# Simulate a tall resolved accessory on the bridge without widening its
# horizontal footprint, to exercise the background-fog depth checks.
bridge = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
cache = UsdGeom.BBoxCache(Usd.TimeCode(0), ['default','render','proxy'])
bridge_range = cache.ComputeWorldBound(s.GetPrimAtPath(bridge)).ComputeAlignedRange()
midpoint = (bridge_range.GetMin()+bridge_range.GetMax())*.5
midpoint[1] = bridge_range.GetMax()[1]+150.
parent_world = UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(bridge))
fixture_world = Gf.Matrix4d(1).SetTranslate(midpoint)
support = UsdGeom.Xform.Define(s,bridge.AppendChild('LoadedBridgeFixtureRegression'))
support.AddTransformOp().Set(fixture_world*parent_world.GetInverse())
blamp = UsdGeom.Cube.Define(s,support.GetPath().AppendChild('Lamp'))
blamp.CreateSizeAttr(1.)
blamp.AddScaleOp().Set(Gf.Vec3f(25.,300.,25.))
augmented = UsdGeom.BBoxCache(Usd.TimeCode(0), ['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(bridge)).ComputeAlignedRange()
assert augmented.GetMax()[1] > bridge_range.GetMax()[1]+100
assert abs(augmented.GetMin()[0]-bridge_range.GetMin()[0]) < .05
print('SYNTHETIC_BRIDGE_FIXTURE bridge combined top',augmented.GetMax()[1],flush=True)

# Preserve the wrapper's normal loader for failure injection.
load = combined._load
root = s.GetRootLayer()
before = root.ExportToString()

# A late failure must restore all existing scene opinions and the fixture.
def fail_after_meter(name):
    mod = load(name)
    if name == 'preview_shoreline_mist_water_20261124':
        def fail(stage, plan): raise RuntimeError('injected late mist failure')
        mod.apply = fail
    return mod
combined._load = fail_after_meter
try:
    combined.apply_stage(s, v, verify_material=False)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:
    assert 'injected late mist failure' in str(e), str(e)
assert root.ExportToString() == before
assert s.GetPrimAtPath(fixture.GetPath())
assert s.GetPrimAtPath(blamp.GetPath())
print('PASS rollback with loaded tall fixture', flush=True)

combined._load = load
combined.apply_stage(s, v, verify_material=False)
research = Sdf.Path('/Research_Water_Level_Deck_20261124')
assert s.GetPrimAtPath(research)
assert s.GetPrimAtPath(research.AppendChild('Calibrated_Rise_Thermometer'))
assert s.GetPrimAtPath('/Distant_Shore_Mist_20261124')
assert s.GetPrimAtPath(research.AppendChild('Researcher_Male'))
assert s.GetPrimAtPath(research.AppendChild('Researcher_Female'))
assert s.GetPrimAtPath(fixture.GetPath())
assert s.GetPrimAtPath(blamp.GetPath())
surface = deck.AppendChild('Cube_001')
for frame in (0,310,620,930,1120,1240):
    ground = UsdGeom.BBoxCache(Usd.TimeCode(frame), ['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(surface)).ComputeAlignedRange().GetMax()[1]
    platform = UsdGeom.Xformable(s.GetPrimAtPath(research)).GetOrderedXformOps()[0].Get(Usd.TimeCode(frame))[1]
    assert abs(ground-platform) < .05, (frame, ground, platform)
print('PASS full preview with loaded tall deck fixture and unchanged loaded asset', flush=True)
