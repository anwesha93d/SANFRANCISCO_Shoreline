"""Preview shoreline mist, gentler water and a research deck with rise meter."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent

def _load(name):
    path=SCRIPTS/(name+'.py')
    spec=spec_from_file_location(name,str(path))
    if not spec or not spec.loader:
        raise RuntimeError('Missing preview helper: '+str(path))
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def apply_stage(stage,viewport,verify_material=True):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and camera first.')
    deck=_load('research_scientists_deck_safe_surface_20261124')
    meter=_load('preview_research_thermometer_20261124')
    mist=_load('preview_shoreline_mist_water_20261124')
    if verify_material:
        mist.validate_in_composer()
    root=stage.GetRootLayer()
    before=root.ExportToString()
    try:
        deck.apply(stage,deck.preflight(stage,viewport))
        meter.apply(stage,meter.preflight(stage,viewport))
        mist.apply(stage,mist.preflight(stage,viewport))
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString()!=before:
            raise RuntimeError('Automatic restoration failed; do not save the scene.') from error
        raise RuntimeError('The preview was not applied; previous scene edits were restored: '+str(error)) from error
    print('Research deck, water-rise meter, shoreline mist and gentler reflections are ready. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before applying the preview.')
    apply_stage(omni.usd.get_context().get_stage(),get_active_viewport())
