"""Remove the reference shoreline created by past_reference_shoreline.py.

Run with SanFrancisco_Past.usd open and playback paused. The open scene is not
saved automatically, so the result can be reviewed before saving.
"""
from pathlib import Path
from pxr import UsdGeom

ROOT='/Past_Shoreline_Reference'

def apply(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if not stage.GetPrimAtPath(ROOT):
        print('The generated shoreline is already absent. No changes made.');return
    before=layer.ExportToString()
    try:
        stage.RemovePrim(ROOT)
        if stage.GetPrimAtPath(ROOT):raise RuntimeError('The shoreline could not be removed from the root layer.')
        # The builder hid the default ground. Restore it only if it still has
        # the authored invisible value and no animated visibility.
        for path in ('/Environment/ground','/Environment/groundCollider'):
            p=stage.GetPrimAtPath(path)
            if p and p.IsA(UsdGeom.Imageable):
                a=UsdGeom.Imageable(p).GetVisibilityAttr()
                if a.Get()=='invisible' and not a.GetTimeSamples():a.Clear()
        # Restore the original 0–100 range only when the builder's range is
        # still in place; retain subsequent changes to the user's timeline.
        if abs(stage.GetStartTimeCode())<1e-8 and abs(stage.GetEndTimeCode()-720.)<1e-8 and abs(stage.GetTimeCodesPerSecond()-60.)<1e-8:
            stage.SetEndTimeCode(100.)
        print('Generated shoreline removed; original ground restored. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer. Do not save the scene.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
