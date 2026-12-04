"""Improve the sea-level display, hide the old test figure and enable replay.

Run once in the active Composer stage with playback paused.  This file never
saves the stage.  The water, bridge, platform and pedestrian keys are untouched.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from pxr import Usd

FOLDER = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name, path):
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Required waterfront update is missing: ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _restore(stage, text):
    root = stage.GetRootLayer()
    if not root.ImportFromString(text) or root.ExportToString() != text:
        raise RuntimeError('Automatic scene restoration failed. Do not save the scene.')

def apply_stage(stage):
    if not stage:
        raise RuntimeError('Open the waterfront stage first.')
    root = stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer() != root:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode() != 0 or stage.GetEndTimeCode() != 1240 or stage.GetTimeCodesPerSecond() != 60:
        raise RuntimeError('Expected the 0–1240 waterfront animation at 60 fps.')
    hide = _load('hide_waterfront_test_person', FOLDER / 'hide_old_test_person.py')
    meter = _load('enlarge_waterfront_meter', FOLDER / 'waterfront_display' / 'enlarge_meter_readout.py')
    before = root.ExportToString()
    # Both preflights are read-only, so no scene edits occur if either fails.
    hide_plan = hide.preflight(stage)
    meter_plan = meter.preflight(stage)
    try:
        hide.apply(stage, hide_plan)
        meter.apply(stage, meter_plan)
        if stage.GetStartTimeCode() != 0 or stage.GetEndTimeCode() != 1240:
            raise RuntimeError('The animation timeline changed unexpectedly.')
    except Exception as error:
        _restore(stage, before)
        raise RuntimeError('No scene changes were kept; previous edits were restored. ' + str(error)) from error
    return before

def run_in_composer():
    import omni.usd
    import omni.timeline
    timeline = omni.timeline.get_timeline_interface()
    if timeline.is_playing():
        raise RuntimeError('Pause playback before running this update.')
    stage = omni.usd.get_context().get_stage()
    previous_looping = bool(timeline.is_looping())
    previous_time = timeline.get_current_time()
    before = apply_stage(stage)
    try:
        # Timeline changes are applied on an app update, so an immediate read
        # can still return the previous setting; do not assert synchronously.
        timeline.set_looping(True)
        timeline.set_current_time(0.0)
    except Exception as error:
        _restore(stage, before)
        timeline.set_looping(previous_looping)
        timeline.set_current_time(previous_time)
        raise RuntimeError('The update failed; prior scene and timeline settings were restored. ' + str(error)) from error
    print('Update ready. Press Play to repeat after the 2100 two-second pause.')
    print('Check the display at the intended camera view. The scene has not been saved.')

if __name__ == '__main__':
    run_in_composer()
