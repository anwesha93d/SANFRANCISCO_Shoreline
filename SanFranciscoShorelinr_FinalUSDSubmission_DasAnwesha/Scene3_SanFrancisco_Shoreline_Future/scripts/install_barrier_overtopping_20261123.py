"""Preview illustrative overtopping, installing the prior barrier if needed."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

def _load(name):
    path = SCRIPTS / (name + '.py')
    spec = spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Missing preview helper: ' + str(path))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def apply_stage(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and camera first.')
    barrier = _load('install_guided_flood_barrier_20261123')
    effect = _load('preview_barrier_overtopping_20261123')
    root = stage.GetRootLayer()
    before = root.ExportToString()
    try:
        if not stage.GetPrimAtPath(barrier.BARRIER):
            barrier.apply(stage, barrier.preflight(stage, viewport))
        effect.apply(stage, effect.preflight(stage, viewport))
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString() != before:
            raise RuntimeError('Automatic restoration failed; do not save the scene.') from error
        raise RuntimeError('The preview was not applied; previous scene edits were restored: ' + str(error)) from error
    print('Barrier overtopping preview ready. The scene has not been saved.')

if __name__ == '__main__':
    import omni.usd, omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before applying the preview.')
    apply_stage(omni.usd.get_context().get_stage(), get_active_viewport())
