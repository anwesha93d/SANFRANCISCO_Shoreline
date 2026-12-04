"""Improve bridge contrast and soften water in the open waterfront scene.

Both guarded changes are applied together. No scene is saved by this script.
"""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name,filename):
    spec=spec_from_file_location(name,str(FOLDER/filename))
    if not spec or not spec.loader: raise RuntimeError('Missing update module: '+filename)
    module=module_from_spec(spec);spec.loader.exec_module(module);return module

def apply_stage(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    bridge=_load('waterfront_bridge_contrast','enhance_bridge_orange.py')
    water=_load('waterfront_soft_water','reduce_water_reflections.py')
    root=stage.GetRootLayer();before=root.ExportToString()
    bp=bridge.preflight(stage);wp=water.preflight(stage)
    try:
        bridge.apply(stage,bp)
        water.apply(stage,wp)
        if bridge._snapshot(stage)!=bp['animation'] or water._animation(stage)!=wp['animation']:
            raise RuntimeError('Waterfront placement or animation changed unexpectedly.')
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString()!=before:
            raise RuntimeError('Restoration failed. Do not save this scene.') from error
        raise RuntimeError('No changes kept; the original scene was restored. '+str(error)) from error
    print('Bridge contrast and softer water are ready. Inspect in Composer before saving.')
    print('The water material is a local asset: keep water_material/Water_Soft_Reflection.mdl with your project.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    # Validate the new MDL in the actual Composer runtime before editing USD.
    _load('waterfront_soft_water_validation','reduce_water_reflections.py').validate_in_composer()
    apply_stage(omni.usd.get_context().get_stage())
