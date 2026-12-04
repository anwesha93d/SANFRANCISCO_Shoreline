"""Slightly strengthen Future shoreline fog while preserving its motion."""
from pathlib import Path
from pxr import Sdf, UsdGeom

ROOT=Sdf.Path('/Shoreline_Flow_Fog_20261126')
MARK='futureFogSlightlyDenser20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_waterfront_partial_working_20261126.usd':
        raise RuntimeError('Open the Future working scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    fog=stage.GetPrimAtPath(ROOT)
    sim=stage.GetPrimAtPath(ROOT.AppendChild('flowSimulate'))
    cloud=stage.GetPrimAtPath(ROOT.AppendPath('flowRender/rayMarch/cloud'))
    if not fog or not sim or not cloud or UsdGeom.Imageable(fog).ComputeVisibility()=='invisible':
        raise RuntimeError('The visible shoreline fog is missing.')
    if cloud.GetCustomDataByKey(MARK):
        print('The slight density increase is already applied.');return
    density=cloud.GetAttribute('densityMultiplier')
    speed=sim.GetAttribute('timeScale')
    if not density or density.Get() is None or density.GetTimeSamples() or density.GetConnections():
        raise RuntimeError('The fog density setting is unavailable or animated.')
    if not speed or speed.Get() is None:
        raise RuntimeError('The fog speed setting is unavailable.')
    before=float(density.Get());old_speed=speed.Get()
    if not .05<=before<=1.0:raise RuntimeError('The fog density is outside the expected range.')
    try:
        if not density.Set(before*1.18):raise RuntimeError('Could not increase the fog density.')
        cloud.SetCustomDataByKey(MARK,1.18)
        if speed.Get()!=old_speed:raise RuntimeError('Unexpected change to fog speed.')
        print('Fog density increased 18%; simulation speed remains',old_speed,'. Stage not saved.')
    except Exception:
        density.Set(before)
        cloud.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
