"""Apply the three requested composition changes as a guarded transaction.

The display, bridge supports and shoreline are all separate, reversible scene
edits. No USD file is saved. All components are preflighted before mutation.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd, UsdGeom

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name, path):
    if not path.is_file():
        raise RuntimeError('Required scene-update file is missing: ' + str(path))
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Could not load ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _snapshot(stage):
    water = stage.GetPrimAtPath('/World/Water')
    bridge = stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    if not water or not bridge:
        raise RuntimeError('Water or the bridge is missing; no changes made.')
    water_attr = water.GetAttribute('xformOp:translate')
    bridge_attr = bridge.GetAttribute('xformOp:translate')
    if not water_attr or not bridge_attr:
        raise RuntimeError('Expected water or bridge animation is missing.')
    times = tuple(float(t) for t in range(0, 1401, 200)) + (1520.0,)
    water_values = tuple(water_attr.Get(Usd.TimeCode(t)) for t in times)
    bridge_values = tuple(bridge_attr.Get(Usd.TimeCode(t)) for t in times)
    matrices = tuple(UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge) for t in (0, 660, 1400, 1520))
    return water_attr, bridge_attr, times, water_values, bridge_values, matrices, (stage.GetStartTimeCode(), stage.GetEndTimeCode())

def apply_all(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront stage and viewport first.')
    meter = _load('meter_left_batch', FOLDER/'waterfront_display'/'move_meter_left_batch.py')
    shore = _load('shore_ground_batch', FOLDER/'shoreline_grounding_module.py')
    bridge = _load('bridge_ground_batch', FOLDER/'bridge_grounding_module.py')
    initial = _snapshot(stage)
    # All expected geometry, keys, edit layers and viewport are checked first.
    meter_plan = meter.preflight(stage, viewport)
    shore_plan = shore.preflight(stage)
    bridge_plan = bridge.preflight(stage)
    applied = []
    try:
        shore.apply(stage, shore_plan)
        applied.append((shore, shore_plan))
        bridge.apply(stage, bridge_plan)
        applied.append((bridge, bridge_plan))
        meter.apply(stage, meter_plan)
        applied.append((meter, meter_plan))
        water_attr, bridge_attr, times, water_values, bridge_values, matrices, timeline = initial
        if (stage.GetStartTimeCode(), stage.GetEndTimeCode()) != timeline:
            raise RuntimeError('Timeline changed unexpectedly.')
        for index, t in enumerate(times):
            if water_attr.Get(Usd.TimeCode(t)) != water_values[index] or bridge_attr.Get(Usd.TimeCode(t)) != bridge_values[index]:
                raise RuntimeError('Water or bridge animation changed at frame %s.' % t)
        bridge_prim = stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
        for index, t in enumerate((0, 660, 1400, 1520)):
            current = UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge_prim)
            if any(abs(current[r][c] - matrices[index][r][c]) > 1e-6 for r in range(4) for c in range(4)):
                raise RuntimeError('Bridge transform changed at frame %s.' % t)
    except Exception as error:
        errors = []
        for module, plan in reversed(applied):
            try:
                module.rollback(stage, plan)
            except Exception as rollback_error:
                errors.append(str(rollback_error))
        if errors:
            raise RuntimeError('Update failed: %s. Some changes could not be restored: %s. Do not save.' % (error, '; '.join(errors))) from error
        print('Update stopped; all completed changes were restored.')
        raise
    print('Completed: meter moved left, bridge foundations and moving sleeves added, and shoreline connected to water.')
    print('Existing bridge/water animation and the 0–1520 timeline are unchanged. Scene not saved.')
    print('Review frames 0 and 1520 in the current camera. Foundations and terrain are illustrative.')

if __name__ == '__main__':
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    apply_all(omni.usd.get_context().get_stage(), get_active_viewport())
