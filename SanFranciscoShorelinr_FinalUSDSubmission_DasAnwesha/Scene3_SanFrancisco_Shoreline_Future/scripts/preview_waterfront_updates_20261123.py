"""Preview display, buoy, skyline and clothing changes without saving."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

FOLDER = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts')

def load(name, filename):
    spec = spec_from_file_location(name, str(FOLDER / filename))
    if not spec or not spec.loader:
        raise RuntimeError('Missing update module: ' + filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def apply_stage(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and its viewport first.')
    display = load('display_rise_signal', 'display_rise_signal.py')
    buoy = load('buoy_wave_preview', 'buoy_wave_preview.py')
    background = load('skyline_casual_preview', 'skyline_casual_preview.py')
    root = stage.GetRootLayer()
    before = root.ExportToString()
    plans = (display.preflight(stage, viewport), buoy.preflight(stage), background.preflight(stage, viewport))
    try:
        display.apply(stage, plans[0])
        buoy.apply(stage, plans[1])
        background.apply(stage, plans[2])
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString() != before:
            raise RuntimeError('Automatic restoration failed; do not save the scene.') from error
        raise RuntimeError('The preview failed and the previous scene was restored: ' + str(error)) from error
    print('Preview ready: display, illustrative buoy motion, skyline and casual walker. Scene not saved.')

if __name__ == '__main__':
    import omni.usd, omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before applying this preview.')
    apply_stage(omni.usd.get_context().get_stage(), get_active_viewport())
