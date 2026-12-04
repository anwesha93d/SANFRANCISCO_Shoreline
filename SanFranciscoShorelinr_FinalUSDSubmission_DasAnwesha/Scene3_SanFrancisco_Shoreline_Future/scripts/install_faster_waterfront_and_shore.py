"""Update the active waterfront stage in one guarded, unsaved operation."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name, filename):
    spec = spec_from_file_location(name, str(FOLDER / filename))
    if not spec or not spec.loader:
        raise RuntimeError('Missing waterfront update: ' + filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def apply_stage(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    fast = _load('waterfront_fast_update', 'speed_up_waterfront_guarded.py')
    shore = _load('waterfront_shore_update', 'textured_shore_rock_finish.py')
    root = stage.GetRootLayer()
    original = root.ExportToString()
    # Verify both changes against the live scene before changing either one.
    timing_plan = fast.preflight(stage)
    shore_plan = shore.preflight(stage)
    try:
        shore.apply(stage, shore_plan)
        fast.apply(stage, timing_plan)
    except Exception as error:
        if not root.ImportFromString(original) or root.ExportToString() != original:
            raise RuntimeError('Restoration failed. Do not save the scene.') from error
        raise RuntimeError('No update was kept; prior scene edits were restored. ' + str(error)) from error
    return original

def run_in_composer():
    import omni.usd
    import omni.timeline
    timeline = omni.timeline.get_timeline_interface()
    if timeline.is_playing():
        raise RuntimeError('Pause playback before running the update.')
    stage = omni.usd.get_context().get_stage()
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    current = timeline.get_current_time()
    old_end = timeline.get_end_time()
    looping = timeline.is_looping()
    zoomed = timeline.is_zoomed()
    zoom_start, zoom_end = timeline.get_zoom_start_time(), timeline.get_zoom_end_time()
    original = apply_stage(stage)
    try:
        timeline.set_end_time(1240.0 / 60.0)
        timeline.set_looping(False)
        timeline.set_zoom_range(0, 1240.0 / 60.0)
        timeline.set_current_time(0)
    except Exception as error:
        root = stage.GetRootLayer()
        if not root.ImportFromString(original) or root.ExportToString() != original:
            raise RuntimeError('Restoration failed. Do not save the scene.') from error
        timeline.set_end_time(old_end)
        timeline.set_looping(looping)
        if zoomed:
            timeline.set_zoom_range(zoom_start, zoom_end)
        else:
            timeline.clear_zoom()
        timeline.set_current_time(current)
        raise RuntimeError('Update failed; previous scene edits were restored. ' + str(error)) from error
    print('Finished: water and waterfront rise through frame 1120, with a two-second hold through frame 1240.')
    print('Inspect the textured shoreline at frames 0 and 1120. This script did not save the scene.')

if __name__ == '__main__':
    run_in_composer()
