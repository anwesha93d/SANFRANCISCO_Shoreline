"""Slow only the Present shoreline NVIDIA Flow simulation; leave USD unsaved."""
from pathlib import Path
from pxr import Usd,UsdGeom

FOG='/Shoreline_Flow_Fog_20261126'
SIM=FOG+'/flowSimulate'
MARK='presentFogSpeedFactor20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_present.usd':
        raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer() or not stage.GetRootLayer().permissionToEdit:
        raise RuntimeError('Select the editable Present root layer before running.')
    fog=stage.GetPrimAtPath(FOG);simulation=stage.GetPrimAtPath(SIM)
    if not fog or not simulation or simulation.GetTypeName()!='FlowSimulate':
        raise RuntimeError('The Present shoreline Flow simulation is missing.')
    if UsdGeom.Imageable(fog).ComputeVisibility()=='invisible':
        raise RuntimeError('The expected shoreline Flow fog is hidden.')
    if simulation.GetCustomDataByKey(MARK):
        print('Fog speed adjustment is already applied; no duplicate change.');return
    speed=simulation.GetAttribute('timeScale')
    if not speed or speed.GetTimeSamples() or speed.GetConnections() or speed.Get() is None:
        raise RuntimeError('The Flow time scale differs from the expected static setting.')
    before=float(speed.Get())
    if not .3<=before<=2.:raise RuntimeError('The existing fog speed is outside the expected range.')
    emitters=[p for p in stage.Traverse() if p.GetParent()==fog and p.GetTypeName()=='FlowEmitterSphere']
    if len(emitters)<5:raise RuntimeError('The expected shoreline fog emitters are missing.')
    if not speed.Set(before*.45):raise RuntimeError('Could not set the fog speed.')
    try:
        simulation.SetCustomDataByKey(MARK,.45)
    except Exception:
        speed.Set(before);raise
    print('Present shoreline Flow runs at 45% of its previous simulation speed.')
    print('Emitter placement, fog density, cameras and other animations unchanged. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
