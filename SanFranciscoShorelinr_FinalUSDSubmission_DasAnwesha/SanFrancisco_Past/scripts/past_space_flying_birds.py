"""Spread the existing past-scene flock while keeping its flight animation.

Run once in the open SanFrancisco_Past scene. Bird translations are expanded
around their shared center at each existing key, preserving the center path,
wing beats, headings, timing, and loop. The scene is left unsaved.
"""
from pathlib import Path
from pxr import Gf,Usd

ROOT='/Past_Wildlife_And_Fog_20261129'
MARK='pastBirdFormationSpread20261130'
SPREAD=1.75

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer before adjusting the birds.')
    root=stage.GetPrimAtPath(ROOT)
    birds=[stage.GetPrimAtPath(ROOT+'/Gull_%d'%i) for i in range(1,5)]
    if not root or any(not p for p in birds):
        raise RuntimeError('The existing four-bird flock was not found.')
    if root.GetCustomDataByKey(MARK):
        print('Bird spacing was already increased; no change repeated.')
        return
    attrs=[p.GetAttribute('xformOp:translate') for p in birds]
    if any(not a or a.GetConnections() for a in attrs):
        raise RuntimeError('The bird positions are not directly editable.')
    times=attrs[0].GetTimeSamples()
    if len(times)<2 or any(a.GetTimeSamples()!=times for a in attrs):
        raise RuntimeError('The bird flight keys do not match; no changes made.')
    original=[[a.Get(Usd.TimeCode(t)) for t in times] for a in attrs]
    if any(v is None for track in original for v in track):
        raise RuntimeError('A bird position key is missing; no changes made.')
    changed=[[] for _ in birds]
    for values in zip(*original):
        center=sum(values,Gf.Vec3d(0,0,0))/4.0
        for i,value in enumerate(values): changed[i].append(center+(value-center)*SPREAD)
    try:
        for a,track in zip(attrs,changed):
            for t,value in zip(times,track):
                if not a.Set(value,Usd.TimeCode(t)): raise RuntimeError('Could not update bird position.')
        root.SetCustomDataByKey(MARK,SPREAD)
        print('Four flying birds spaced 75% farther apart; flight timing and flock path preserved. Scene not saved.')
    except Exception:
        for a,track in zip(attrs,original):
            for t,value in zip(times,track): a.Set(value,Usd.TimeCode(t))
        root.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before adjusting the birds.')
    apply(omni.usd.get_context().get_stage())
