"""Set a moderate walking pace and use a subtly layered sunset HDR.

Run paused in the open past scene. The swan's footsteps, translation and turns
remain synchronized. The sunless original sky HDR remains untouched.
"""
from pathlib import Path
from pxr import Sdf,Usd,UsdSkel

ROOT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past')
SKY=ROOT/'assets'/'past_sunset_layered_sunless.hdr'
SWAN='/Past_Cinematic_Swans_20261129/WalkingSwan'
MARK='pastWalkingSwanSpeed20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer first.')
    swan=stage.GetPrimAtPath(SWAN); sky=stage.GetPrimAtPath('/Environment/Sky')
    if not swan or not sky or not SKY.is_file():
        raise RuntimeError('The walking swan or layered sky asset is missing.')
    speed=swan.GetCustomDataByKey(MARK)
    if speed not in (0.5,0.75):raise RuntimeError('The swan speed differs from the expected previous adjustment.')
    sky_attr=sky.GetAttribute('inputs:texture:file')
    if not sky_attr or sky_attr.GetTimeSamples() or sky_attr.GetConnections():
        raise RuntimeError('The sky texture is not static; no changes made.')
    old_sky=sky_attr.Get()
    if not old_sky or Path(old_sky.path).name not in ('past_sunset_sunless.hdr','past_sunset_layered_sunless.hdr'):
        raise RuntimeError('The current sky differs from the expected sunset; no changes made.')
    anims=[p for p in Usd.PrimRange(swan) if p.IsA(UsdSkel.Animation)]
    if len(anims)!=1:raise RuntimeError('Expected one walking-swan animation.')
    attrs=[swan.GetAttribute('xformOp:translate'),swan.GetAttribute('xformOp:rotateY')]
    attrs += [anims[0].GetAttribute(n) for n in ('rotations','translations','scales')]
    if any(not a or a.GetConnections() or len(a.GetTimeSamples())<2 for a in attrs):
        raise RuntimeError('The walking animation differs from expected; no changes made.')
    orig=[(a,[(t,a.Get(Usd.TimeCode(t))) for t in a.GetTimeSamples()]) for a in attrs]
    if any(v is None for a,keys in orig for t,v in keys):
        raise RuntimeError('A walking animation sample is missing.')
    try:
        if speed==0.5:
            for a,keys in orig:
                for t,v in keys:a.ClearAtTime(Usd.TimeCode(t))
                for t,v in keys:
                    if not a.Set(v,Usd.TimeCode(t*2.0/3.0)):raise RuntimeError('Could not adjust walking speed.')
            swan.SetCustomDataByKey(MARK,0.75)
        sky_attr.Set(Sdf.AssetPath(str(SKY).replace('\\','/')))
        print('Walking swan set to a moderate 75% of its original speed; layered sunset applied. Scene not saved.')
    except Exception:
        if speed==0.5:
            for a,keys in orig:
                for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
                for t,v in keys:a.Set(v,Usd.TimeCode(t))
            swan.SetCustomDataByKey(MARK,speed)
        sky_attr.Set(old_sky)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before making the adjustment.')
    apply(omni.usd.get_context().get_stage())
