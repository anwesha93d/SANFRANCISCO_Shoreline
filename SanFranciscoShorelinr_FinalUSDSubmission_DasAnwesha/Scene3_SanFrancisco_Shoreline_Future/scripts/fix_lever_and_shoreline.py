"""Improve visibility of the existing levers and exposed shoreline.

Run once in Composer.  Both changes are preflighted before mutation; a
failure restores completed edits.  No scene file is saved by this script.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd, UsdGeom

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
FRAMES = (0.0, 660.0, 1400.0, 1520.0)

def _load(name, path):
    if not path.is_file():
        raise RuntimeError('Required update file missing: ' + str(path))
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Could not load ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _snapshot(stage):
    paths = (
        ('/World/Water', 'xformOp:translate'),
        ('/World/Waterfront_Reference_Models/MOVING_overlook_deck', 'xformOp:translate'),
        ('/World/Golden_Gate_Bridge_Connected', 'xformOp:translate'),
        ('/Concept_GoldenGate_LeverLift/TowerLever_01/LeverBeam', 'xformOp:rotateX'),
        ('/Concept_GoldenGate_LeverLift/TowerLever_02/LeverBeam', 'xformOp:rotateX'),
    )
    attrs=[]
    for path, name in paths:
        prim=stage.GetPrimAtPath(path)
        attr=prim.GetAttribute(name) if prim else None
        if not attr:
            raise RuntimeError('Expected animation is missing: '+path+'.'+name)
        attrs.append((attr, tuple(attr.GetTimeSamples()), tuple(attr.Get(Usd.TimeCode(t)) for t in FRAMES)))
    return attrs, (stage.GetStartTimeCode(), stage.GetEndTimeCode(), stage.GetTimeCodesPerSecond())

def apply_all(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first; no changes made.')
    shore=_load('shore_highwater_update', FOLDER/'shoreline_highwater_grounding.py')
    lever=_load('lever_visibility_update', FOLDER/'lever_visibility_module.py')
    original=_snapshot(stage)
    shore_plan=shore.preflight(stage)
    lever_plan=lever.preflight(stage)
    applied=[]
    try:
        shore.apply(stage,shore_plan)
        applied.append((shore,shore_plan))
        lever.apply(stage,lever_plan)
        applied.append((lever,lever_plan))
        attrs,timing=original
        if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond()) != timing:
            raise RuntimeError('Timeline settings changed unexpectedly.')
        for attr,times,values in attrs:
            if tuple(attr.GetTimeSamples()) != times or tuple(attr.Get(Usd.TimeCode(t)) for t in FRAMES) != values:
                raise RuntimeError('Existing animation changed: '+str(attr.GetPath()))
    except Exception as error:
        failures=[]
        for module,plan in reversed(applied):
            try:
                module.rollback(stage,plan)
            except Exception as restore_error:
                failures.append(str(restore_error))
        if failures:
            raise RuntimeError('Update failed: %s. Some changes could not be restored: %s. Do not save.' % (error,'; '.join(failures))) from error
        print('Update stopped; completed changes were restored.')
        raise
    print('Updated the exposed shoreline and added true-angle lever indicators.')
    print('Water, platform, bridge, lever motion, and timeline remain unchanged. Scene not saved.')
    print('Check frames 0 and 1520 and playback in Composer. The shoreline and lever are illustrative.')

if __name__ == '__main__':
    import omni.usd
    apply_all(omni.usd.get_context().get_stage())
