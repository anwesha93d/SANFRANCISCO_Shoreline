"""Keep the slower 2030–2100 rise, hold, and remove the visual rewind.

Run with playback paused in USD Composer. The update preflights every module,
restores the original authored values if an error occurs, and does not save.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
WAVE_PATH = '/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader'
WAVE_NAME = 'inputs:level_progressive_v_motion'
END = 1520.0
FPS = 60.0

def _load(name, path):
    if not path.is_file():
        raise RuntimeError('Required file missing: ' + str(path))
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Cannot load timing module: ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _wave_plan(stage):
    prim = stage.GetPrimAtPath(WAVE_PATH)
    attr = prim.GetAttribute(WAVE_NAME) if prim else None
    root = stage.GetRootLayer()
    times = [0.0, 1400.0, 1520.0, 1940.0]
    if not attr or attr.GetTimeSamples() != times:
        raise RuntimeError('Wave timing differs from the expected slowed scene; no changes made.')
    stack = attr.GetPropertyStack()
    if not stack or stack[0].layer != root or root.ListTimeSamplesForPath(attr.GetPath()) != times:
        raise RuntimeError('A stronger layer controls the wave motion; no changes made.')
    values = [attr.Get(Usd.TimeCode(t)) for t in times]
    old_end = root.QueryTimeSample(attr.GetPath(), times[-1])
    if old_end is None or any(v is None for v in values):
        raise RuntimeError('Wave samples are unavailable; no changes made.')
    base = values[0]
    if any(abs(values[i] - (base+d)) > 1e-4 for i,d in enumerate((0.0,7.0,7.6,9.7))):
        raise RuntimeError('Wave values differ from the expected slowed scene; no changes made.')
    return {'attr': attr, 'restore': old_end, 'forward': values[:3], 'applied': False}

def _wave_apply(plan):
    attr = plan['attr']
    try:
        if not attr.ClearAtTime(Usd.TimeCode(1940)):
            raise RuntimeError('Could not remove the post-end wave key.')
        if attr.GetTimeSamples() != [0.0, 1400.0, 1520.0]:
            raise RuntimeError('Unexpected composed wave samples.')
        for t,v in zip((0,1400,1520),plan['forward']):
            if abs(attr.Get(Usd.TimeCode(t))-v) > 1e-5:
                raise RuntimeError('An earlier wave sample changed.')
        plan['applied'] = True
    except Exception:
        attr.Set(plan['restore'], Usd.TimeCode(1940))
        raise

def _wave_restore(plan):
    if not plan['attr'].Set(plan['restore'], Usd.TimeCode(1940)):
        raise RuntimeError('Could not restore the wave key.')
    plan['applied'] = False

def apply_forward(stage, timeline):
    if not stage or not timeline:
        raise RuntimeError('Open the waterfront scene first; no changes made.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('The root layer must be editable; no changes made.')
    if abs(stage.GetTimeCodesPerSecond()-FPS)>1e-8:
        raise RuntimeError('Expected 60 time codes per second; no changes made.')
    if abs(stage.GetStartTimeCode())>1e-8 or abs(stage.GetEndTimeCode()-1940)>1e-8:
        raise RuntimeError('Expected the prior 0–1940 timeline; no changes made.')
    if timeline.is_playing():
        raise RuntimeError('Pause playback before running this update; no changes made.')
    scene_mod = _load('forward_waterfront_scene', FOLDER/'forward_waterfront_scene.py')
    display_mod = _load('forward_hold_display', FOLDER/'waterfront_display'/'forward_hold_display.py')
    # Each preflight is read-only. Do not mutate until all have succeeded.
    scene_plan = scene_mod.preflight(stage)
    display_plan = display_mod.preflight_display(stage)
    wave_plan = _wave_plan(stage)
    had_end = root.HasEndTimeCode()
    old_end = root.endTimeCode if had_end else None
    was_looping = bool(timeline.is_looping())
    was_zoomed = bool(timeline.is_zoomed())
    old_zoom_start = timeline.get_zoom_start_time()
    old_zoom_end = timeline.get_zoom_end_time()
    old_current_time = timeline.get_current_time()
    applied = []
    try:
        scene_mod.apply(stage, scene_plan)
        applied.append('scene')
        display_mod.apply_display(stage, display_plan)
        applied.append('display')
        _wave_apply(wave_plan)
        applied.append('wave')
        applied.append('timeline')
        stage.SetEndTimeCode(END)
        timeline.set_end_time(END/FPS)
        timeline.set_looping(False)
        timeline.set_zoom_range(0.0, END/FPS)
        timeline.set_current_time(0.0)
        if abs(stage.GetEndTimeCode()-END)>1e-8:
            raise RuntimeError('The new timeline end did not compose.')
    except Exception as error:
        errors = []
        for item in reversed(applied):
            try:
                if item == 'timeline':
                    if had_end: root.endTimeCode = old_end
                    else: root.ClearEndTimeCode()
                    timeline.set_end_time(1940.0/FPS)
                    timeline.set_looping(was_looping)
                    if was_zoomed: timeline.set_zoom_range(old_zoom_start,old_zoom_end)
                    else: timeline.clear_zoom()
                    timeline.set_current_time(old_current_time)
                elif item == 'wave': _wave_restore(wave_plan)
                elif item == 'display': display_mod.restore_display(stage, display_plan)
                elif item == 'scene': scene_mod.rollback(stage, scene_plan)
            except Exception as restore_error:
                errors.append(item + ': ' + str(restore_error))
        if errors:
            raise RuntimeError('Update failed: %s. Some changes could not be restored: %s. Do not save.' % (error, '; '.join(errors))) from error
        print('Timing update stopped; previous scene and timeline settings restored.')
        raise
    print('Forward-only sea-level rise: frame 0 (2030) to 1400 (2100).')
    print('2100 holds through frame 1520 for two seconds; backward keys removed.')
    print('Water, platform, walkway and display retain the same forward timing.')
    print('Looping disabled; timeline reset to frame 0. Scene has not been saved.')
    print('Play once in Composer; check frame 660 = 2063 / 39.9 cm and 1400–1520 = 2100 / 134.1 cm.')

if __name__=='__main__':
    import omni.usd
    import omni.timeline
    apply_forward(omni.usd.get_context().get_stage(), omni.timeline.get_timeline_interface())
