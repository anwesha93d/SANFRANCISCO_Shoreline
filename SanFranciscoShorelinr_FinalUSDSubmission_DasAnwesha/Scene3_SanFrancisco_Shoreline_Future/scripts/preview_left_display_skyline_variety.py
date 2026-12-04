"""Preview the display, skyline and clothing changes together."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

SCRIPTS = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts')

def _load(name):
    path = SCRIPTS / (name + '.py')
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Missing preview module: ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def apply_stage(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and viewport first.')
    modules = [_load(name) for name in ('preview_display_left', 'preview_skyline_depth', 'preview_clothing_variety')]
    root = stage.GetRootLayer()
    before = root.ExportToString()
    plans = [module.preflight(stage, viewport) for module in modules]
    try:
        for module, plan in zip(modules, plans):
            module.apply(stage, plan)
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString() != before:
            raise RuntimeError('Automatic restoration failed; do not save the scene.') from error
        raise RuntimeError('The preview failed; previous scene edits were restored: ' + str(error)) from error
    print('Display, skyline and clothing preview ready. The scene has not been saved.')

if __name__ == '__main__':
    import omni.usd, omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before applying the preview.')
    apply_stage(omni.usd.get_context().get_stage(), get_active_viewport())
