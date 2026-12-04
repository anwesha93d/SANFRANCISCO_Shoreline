"""Apply the requested bridge enlargement and restore wave detail together.

Open the existing waterfront scene and pause playback before running. This
script does not save the stage. Both edits are guarded and rolled back together
if anything fails.
"""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')

def _load(name,filename):
    spec=spec_from_file_location(name,str(FOLDER/filename))
    if not spec or not spec.loader:raise RuntimeError('Missing update module: '+filename)
    module=module_from_spec(spec);spec.loader.exec_module(module);return module

def apply_stage(stage):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    bridge=_load('aligned_bridge_enlargement','enlarge_bridge_aligned.py')
    water=_load('restore_original_wave_detail','restore_previous_wave_detail.py')
    root=stage.GetRootLayer();before=root.ExportToString()
    bp=bridge.preflight(stage);wp=water.preflight(stage)
    try:
        bridge.apply(stage,bp)
        water.apply(stage,wp)
        if bridge._snapshot(stage)!=bp['snapshot'] or water._snapshot(stage)!=wp['snapshot']:
            raise RuntimeError('An existing animation changed unexpectedly.')
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString()!=before:
            raise RuntimeError('Automatic restoration failed. Do not save the scene.') from error
        raise RuntimeError('No changes kept; previous scene edits restored. '+str(error)) from error
    print('Bridge enlarged with aligned supports, and the previous wave surface restored.')
    print('Inspect in Composer at frames 0 and 1120. This script did not save the scene.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    _load('wave_validation','restore_previous_wave_detail.py').validate_in_composer()
    apply_stage(omni.usd.get_context().get_stage())
