"""Preview the lowered distant shore and the precomputed PhysX moored boat."""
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
    shore = _load('lower_distant_shore_20261123')
    boat = _load('install_moored_boat_physx_20261123')
    root = stage.GetRootLayer()
    before = root.ExportToString()
    try:
        if not stage.GetPrimAtPath('/Distant_Shore_Natural_Finish_20261123'):
            finish = _load('repair_rocky_shore_20261123')
            finish.apply(stage, finish.preflight(stage, viewport))
        shore.apply(stage, shore.preflight(stage, viewport))
        boat.apply(stage, boat.preflight(stage, viewport))
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString() != before:
            raise RuntimeError('Automatic restoration failed; do not save the scene.') from error
        raise RuntimeError('The preview was not applied; previous scene edits were restored: ' + str(error)) from error
    print('Lower shoreline and moored boat preview ready. The scene has not been saved.')

if __name__ == '__main__':
    import omni.usd, omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before applying the preview.')
    apply_stage(omni.usd.get_context().get_stage(), get_active_viewport())
