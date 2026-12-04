"""Slow the foreground walking swan while keeping gait and travel in sync.

Run in the open past scene. The existing 0-800 timeline remains unchanged.
Only the walking swan is affected; save the USD after reviewing playback.
"""
from pathlib import Path
from pxr import Usd, UsdSkel

SWAN = '/Past_Cinematic_Swans_20261129/WalkingSwan'
MARK = 'pastWalkingSwanSpeed20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer before adjusting the swan.')
    root = stage.GetPrimAtPath(SWAN)
    if not root:
        raise RuntimeError('The foreground walking swan was not found.')
    if root.GetCustomDataByKey(MARK):
        print('The walking swan is already slowed; no second adjustment made.')
        return
    anims = [p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Animation)]
    if len(anims) != 1:
        raise RuntimeError('Expected one animated walking-swan rig; nothing changed.')
    attrs = [root.GetAttribute('xformOp:translate'), root.GetAttribute('xformOp:rotateY')]
    attrs += [anims[0].GetAttribute(n) for n in ('rotations', 'translations', 'scales')]
    if any(not a or a.GetConnections() or len(a.GetTimeSamples()) < 2 for a in attrs):
        raise RuntimeError('Walking motion differs from the expected setup; nothing changed.')
    start, end = stage.GetStartTimeCode(), stage.GetEndTimeCode()
    if start != 0 or end < 800:
        raise RuntimeError('Expected the existing past-scene timeline through frame 800.')
    originals = [(a, [(t, a.Get(Usd.TimeCode(t))) for t in a.GetTimeSamples()]) for a in attrs]
    if any(v is None for _, keys in originals for _, v in keys):
        raise RuntimeError('A walking animation sample is missing; nothing changed.')
    try:
        for a, keys in originals:
            for t, _ in keys:
                a.ClearAtTime(Usd.TimeCode(t))
            for t, value in keys:
                if not a.Set(value, Usd.TimeCode(start + (t - start) * 2.0)):
                    raise RuntimeError('Could not write a slowed walking sample.')
        root.SetCustomDataByKey(MARK, 0.5)
        print('Walking swan travel, turning and leg motion slowed to half speed. Scene not saved.')
    except Exception:
        for a, keys in originals:
            for t in a.GetTimeSamples():
                a.ClearAtTime(Usd.TimeCode(t))
            for t, value in keys:
                a.Set(value, Usd.TimeCode(t))
        root.ClearCustomDataByKey(MARK)
        raise

if __name__ == '__main__':
    import omni.timeline, omni.usd
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before adjusting the swan.')
    apply(omni.usd.get_context().get_stage())
