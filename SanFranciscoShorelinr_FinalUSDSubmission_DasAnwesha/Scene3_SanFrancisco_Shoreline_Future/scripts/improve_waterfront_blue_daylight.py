"""Improve the open waterfront's daylight sky and existing water color.

Run once with playback paused in Composer. The update never saves the stage.
"""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name,filename):
    spec=spec_from_file_location(name,str(FOLDER/filename))
    if not spec or not spec.loader: raise RuntimeError('Missing lighting update: '+filename)
    module=module_from_spec(spec);spec.loader.exec_module(module);return module

def apply_stage(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    sky=_load('waterfront_bluer_sky','brighter_waterfront_sky.py')
    water=_load('waterfront_blue_water','adjust_water_blue_tint.py')
    root=stage.GetRootLayer();before=root.ExportToString()
    sky_plan=sky.preflight(stage);water_plan=water.preflight(stage)
    try:
        sky.apply(stage,sky_plan)
        water.apply(stage,water_plan)
        if sky._animation(stage)!=sky_plan['animation'] or water._animation(stage)!=water_plan['animation']:
            raise RuntimeError('Existing animation or timeline changed unexpectedly.')
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString()!=before:
            raise RuntimeError('Could not restore the scene. Do not save.') from error
        raise RuntimeError('No changes kept; the scene was restored. '+str(error)) from error
    print('Daylight and blue-water preview ready. Check in Stage Lights at frames 0 and 1120; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    apply_stage(omni.usd.get_context().get_stage())
