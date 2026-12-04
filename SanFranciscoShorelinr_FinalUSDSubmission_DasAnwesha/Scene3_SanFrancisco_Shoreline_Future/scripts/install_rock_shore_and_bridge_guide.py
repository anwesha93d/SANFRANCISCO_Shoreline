"""One-step, reversible waterfront update for the open USD Composer stage.

This script does not save the stage. It checks both changes before editing,
and restores the root layer exactly if construction fails.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd, UsdGeom

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
FRAMES = (0, 200, 400, 600, 660, 800, 1000, 1200, 1400, 1520)
ATTRIBUTES = (
    ('/World/Water', 'xformOp:translate'),
    ('/World/Waterfront_Reference_Models/MOVING_overlook_deck', 'xformOp:translate'),
    ('/World/Golden_Gate_Bridge_Connected', 'xformOp:translate'),
    ('/Concept_GoldenGate_LeverLift/TowerLever_01/LeverBeam', 'xformOp:rotateX'),
    ('/Concept_GoldenGate_LeverLift/TowerLever_02/LeverBeam', 'xformOp:rotateX'),
)

def _load(name, filename):
    spec = spec_from_file_location(name, str(FOLDER / filename))
    if not spec or not spec.loader:
        raise RuntimeError('Could not load the waterfront update: ' + filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _motion_snapshot(stage):
    data = []
    for path, name in ATTRIBUTES:
        prim = stage.GetPrimAtPath(path)
        attr = prim.GetAttribute(name) if prim else None
        if not attr:
            raise RuntimeError('Expected animation is missing: ' + path + '.' + name)
        times = tuple(attr.GetTimeSamples())
        data.append((path, name, times, tuple(attr.Get(Usd.TimeCode(t)) for t in times),
                     tuple(attr.Get(Usd.TimeCode(t)) for t in FRAMES)))
    metadata = (stage.GetStartTimeCode(), stage.GetEndTimeCode(),
                stage.GetTimeCodesPerSecond(), stage.GetFramesPerSecond())
    return (metadata, data)

def apply_all(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and its viewport first.')
    rock = _load('waterfront_rock_update', 'coastal_rock_grounding.py')
    bridge = _load('waterfront_bridge_update', 'bridge_impact_indicator.py')
    root = stage.GetRootLayer()
    before = root.ExportToString()
    motion = _motion_snapshot(stage)
    # Both guards must pass before either change is made.
    rock_plan = rock.preflight(stage)
    bridge_plan = bridge.preflight(stage, viewport)
    try:
        rock.apply(stage, rock_plan)
        bridge.apply(stage, bridge_plan)
        if _motion_snapshot(stage) != motion:
            raise RuntimeError('Existing animation or timeline changed unexpectedly.')
    except Exception as error:
        issues = []
        for component, plan in ((bridge, bridge_plan), (rock, rock_plan)):
            try:
                component.rollback(stage, plan)
            except Exception as restore_error:
                issues.append(str(restore_error))
        if root.ExportToString() != before:
            try:
                if not root.ImportFromString(before) or root.ExportToString() != before:
                    raise RuntimeError('Restored layer does not match the original.')
            except Exception as restore_error:
                raise RuntimeError('Update failed and automatic restoration failed; do not save the stage. '
                                   + str(restore_error)) from error
        if issues:
            print('Component restoration needed a full layer restore:', '; '.join(issues))
        raise RuntimeError('No update was kept; the previous stage edits were restored. ' + str(error)) from error
    print('Waterfront update complete. Preview the shoreline and bridge indicator at frames 0 and 1400.')
    print('Your stage has not been saved by this script.')
    return (rock, rock_plan, bridge, bridge_plan)

if __name__ == '__main__':
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    apply_all(omni.usd.get_context().get_stage(), get_active_viewport())
