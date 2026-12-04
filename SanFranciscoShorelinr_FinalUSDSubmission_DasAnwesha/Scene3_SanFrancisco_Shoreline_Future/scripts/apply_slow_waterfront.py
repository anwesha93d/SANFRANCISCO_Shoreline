"""Coordinate the slowed waterfront, display, wave and existing person.

Run in USD Composer. All preflights occur before mutation. A failed update
restores the prior authored opinions. The open scene is never saved here.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
END = 1940.0
WAVE_PATH = '/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader'
WAVE_NAME = 'inputs:level_progressive_v_motion'
OLD_WAVE_TIMES = [0.0, 100.0, 700.0]
NEW_WAVE_TIMES = [0.0, 1400.0, 1520.0, 1940.0]

def _load(name, path):
    if not path.is_file():
        raise RuntimeError('Required timing file is missing: ' + str(path))
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Cannot load timing module: ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _wave_preflight(stage):
    prim = stage.GetPrimAtPath(WAVE_PATH)
    attr = prim.GetAttribute(WAVE_NAME) if prim else None
    root = stage.GetRootLayer()
    if not attr or attr.GetTimeSamples() != OLD_WAVE_TIMES:
        raise RuntimeError('Existing water-wave motion keys differ from the expected scene; no changes made.')
    stack = attr.GetPropertyStack()
    if not stack or stack[0].layer != root:
        raise RuntimeError('A stronger layer controls water-wave motion; no changes made.')
    values = [attr.Get(Usd.TimeCode(t)) for t in OLD_WAVE_TIMES]
    original = [root.QueryTimeSample(attr.GetPath(), t) for t in OLD_WAVE_TIMES]
    if any(v is None for v in values + original):
        raise RuntimeError('Cannot read water-wave motion values; no changes made.')
    if abs(values[1] - values[0] - 1.0) > 1e-4 or abs(values[2] - values[0] - 7.0) > 1e-4:
        raise RuntimeError('Water-wave motion differs from the expected values; no changes made.')
    return {'attr': attr, 'values': values, 'original': original}

def _restore_wave(plan):
    attr = plan['attr']
    for t in sorted(set(OLD_WAVE_TIMES + NEW_WAVE_TIMES)):
        attr.ClearAtTime(Usd.TimeCode(t))
    for t, v in zip(OLD_WAVE_TIMES, plan['original']):
        if not attr.Set(v, Usd.TimeCode(t)):
            raise RuntimeError('Could not restore original wave motion.')

def _apply_wave(plan):
    attr = plan['attr']
    base = plan['values'][0]
    # Half the original wave speed while the level rises, holds and resets.
    values = [base, base + 7.0, base + 7.6, base + 9.7]
    try:
        for t in OLD_WAVE_TIMES:
            attr.ClearAtTime(Usd.TimeCode(t))
        for t, v in zip(NEW_WAVE_TIMES, values):
            if not attr.Set(v, Usd.TimeCode(t)):
                raise RuntimeError('Could not update wave motion at frame ' + str(t))
        if attr.GetTimeSamples() != NEW_WAVE_TIMES:
            raise RuntimeError('Water-wave timing did not compose as expected.')
        for t, v in zip(NEW_WAVE_TIMES, values):
            if abs(attr.Get(Usd.TimeCode(t)) - v) > 1e-4:
                raise RuntimeError('Water-wave value mismatch at frame ' + str(t))
    except Exception:
        _restore_wave(plan)
        raise

def apply_update(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first; no changes made.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('The root layer must be the editable target; no changes made.')
    if abs(stage.GetTimeCodesPerSecond()-60.0) > 1e-8:
        raise RuntimeError('Expected 60 time codes per second; no changes made.')
    if abs(stage.GetStartTimeCode()) > 1e-8 or abs(stage.GetEndTimeCode()-700.0) > 1e-8:
        raise RuntimeError('The stage timeline differs from the expected 0–700 range; no changes made.')
    scene_mod = _load('waterfront_scene_timing', FOLDER/'retime_waterfront_scene.py')
    display_mod = _load('waterfront_display_timing', FOLDER/'waterfront_display'/'slow_reset_display.py')
    person_mod = _load('waterfront_person_timing', FOLDER/'loop_existing_person_retime.py')
    scene_plan = scene_mod.preflight(stage)
    display_plan = display_mod.preflight_display(stage)
    wave_plan = _wave_preflight(stage)
    person_plan = person_mod.prepare_person_loop(stage)
    had_end = root.HasEndTimeCode()
    old_end = root.endTimeCode if had_end else None
    applied = []
    try:
        scene_mod.apply(stage, scene_plan)
        applied.append('scene')
        display_mod.apply_display(stage, display_plan)
        applied.append('display')
        _apply_wave(wave_plan)
        applied.append('wave')
        if person_plan is not None:
            person_mod.apply_person_loop(person_plan)
            applied.append('person')
        applied.append('end')
        stage.SetEndTimeCode(END)
        if abs(stage.GetEndTimeCode() - END) > 1e-8:
            raise RuntimeError('The new timeline end did not compose.')
    except Exception as error:
        errors = []
        for item in reversed(applied):
            try:
                if item == 'end':
                    if had_end: root.endTimeCode = old_end
                    else: root.ClearEndTimeCode()
                elif item == 'person': person_mod.rollback_person_loop(person_plan)
                elif item == 'wave': _restore_wave(wave_plan)
                elif item == 'display': display_mod.restore_display(stage, display_plan)
                elif item == 'scene': scene_mod.rollback(stage, scene_plan)
            except Exception as rollback_error:
                errors.append(item + ': ' + str(rollback_error))
        if errors:
            raise RuntimeError('Update failed: %s. Some changes could not be restored: %s. Do not save.' % (error, '; '.join(errors))) from error
        print('Timing update stopped; prior authored timing restored.')
        raise
    print('Rise: frame 0–1400 (about 23.3 sec at 60 time codes/sec).')
    print('2100 hold: frame 1400–1520 (2 sec); presentation reset: frame 1520–1940 (7 sec).')
    print('Water, platform, walkway, mounted lights, meter and graph are synchronized.')
    print('Water waves continue at half their old speed throughout, including the hold.')
    print('Existing person idle was slowed and extended.' if person_plan is not None else 'No existing test person found; no person was added.')
    print('Timeline end: 1940. The stage has not been saved; check playback and the timeline range.')

if __name__ == '__main__':
    import omni.usd
    apply_update(omni.usd.get_context().get_stage())
