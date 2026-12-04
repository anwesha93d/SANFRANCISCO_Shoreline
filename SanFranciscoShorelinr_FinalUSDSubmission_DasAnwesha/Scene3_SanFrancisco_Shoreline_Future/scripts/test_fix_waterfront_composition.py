"""Isolated tests for the three-part composition update; never saves the scene."""
import sys, types, importlib.util
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom

folder = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
source_path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
spec = importlib.util.spec_from_file_location('composition_test', str(folder/'fix_waterfront_composition.py'))
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

def open_copy():
    original = Sdf.Layer.FindOrOpen(source_path)
    layer = Sdf.Layer.CreateAnonymous('composition-test.usda')
    layer.TransferContent(original)
    # Anonymous layers have no filesystem anchor for this relative payload.
    bridge_spec = layer.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    original_payloads = bridge_spec.GetInfo('payload').GetAppliedItems()
    absolute = Path(source_path).parent / original_payloads[0].assetPath
    bridge_spec.SetInfo('payload', Sdf.PayloadListOp.CreateExplicit([
        Sdf.Payload(str(absolute), original_payloads[0].primPath, original_payloads[0].layerOffset)
    ]))
    stage = Usd.Stage.Open(layer, load=Usd.Stage.LoadNone)
    for path in ('/SeaLevelDisplay_Installed', '/World/Golden_Gate_Bridge_Connected', '/SanFrancisco_City_Backdrop'):
        stage.Load(path)
    return stage, layer

def make_view(stage):
    sign = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
    body = stage.GetPrimAtPath('/SeaLevelDisplay_Installed/Body')
    matrix = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(body)
    center = matrix.Transform(Gf.Vec3d(0, 0, 0))
    angle = float(sign.GetAttribute('xformOp:rotateY:displayPlacement').Get())
    rotation = Gf.Rotation(Gf.Vec3d(0, 1, 0), angle)
    camera_world = Gf.Matrix4d(1).SetRotate(rotation)
    camera_world.SetTranslateOnly(center + rotation.TransformDir(Gf.Vec3d(0, 0, 2200)))
    camera = Gf.Camera(); camera.horizontalAperture = 36
    return types.SimpleNamespace(view=camera_world.GetInverse(), projection=camera.frustum.ComputeProjectionMatrix())

stage, layer = open_copy(); view = make_view(stage)
water = stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
original_samples = [(t, water.Get(Usd.TimeCode(t))) for t in water.GetTimeSamples()]
module.apply_all(stage, view)
assert stage.GetPrimAtPath('/Illustrative_SF_ShoreGround/SlopingShore')
assert stage.GetPrimAtPath('/Concept_GoldenGate_LeverLift/BridgeGrounding/FixedPier_01')
assert stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected/BridgeGroundingSleeves/RisingSleeve_04')
assert [(t, water.Get(Usd.TimeCode(t))) for t in water.GetTimeSamples()] == original_samples
print('PASS all three changes on an isolated stage')

stage2, layer2 = open_copy(); view2 = make_view(stage2)
before = layer2.ExportToString()
original_load = module._load
def inject_failure(name, path):
    submodule = original_load(name, path)
    if name == 'meter_left_batch':
        def fail(stage, plan):
            raise RuntimeError('Injected late failure')
        submodule.apply = fail
    return submodule
module._load = inject_failure
try:
    module.apply_all(stage2, view2)
    raise AssertionError('Injected failure was not raised')
except RuntimeError as error:
    assert 'Injected late failure' in str(error)
assert layer2.ExportToString() == before, 'rollback did not restore exact root contents'
print('PASS late-failure rollback restores exact root-layer content')
