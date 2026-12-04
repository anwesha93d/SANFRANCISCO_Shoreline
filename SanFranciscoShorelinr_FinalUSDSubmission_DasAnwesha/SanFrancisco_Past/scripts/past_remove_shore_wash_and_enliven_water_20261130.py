"""Hide the distracting rock-edge wash and modestly enliven the ocean.

Runs in the open past scene. It preserves all other scene elements and does
not save, so the user's current unsaved work remains under their control.
"""
import math
from pathlib import Path
from pxr import Gf, Usd, UsdGeom

SHADER='/Past_Realistic_Ocean_20261129/Looks/Ocean/Shader'
WASH='/Past_Shore_Wash_20261130'
IMPACT='/Past_Rock_Wave_Impact_20261130'
MARK='pastEnlivenWater20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer() or not stage.GetRootLayer().permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    shader=stage.GetPrimAtPath(SHADER)
    if not shader:raise RuntimeError('The expected ocean shader is missing.')
    if shader.GetCustomDataByKey(MARK):
        print('The water motion adjustment is already applied.');return
    attrs=[shader.GetAttribute('inputs:level_progressive_v_motion'),shader.GetAttribute('inputs:waves_phase')]
    strength=shader.GetAttribute('inputs:waves_strength')
    if not strength or strength.GetConnections() or strength.GetTimeSamples() or strength.Get() is None:
        raise RuntimeError('The ocean wave strength differs from the expected setting.')
    if any(not a or a.GetConnections() or len(a.GetTimeSamples())<17 for a in attrs):
        raise RuntimeError('The ocean animation differs from the expected setting.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()<800:
        raise RuntimeError('The expected 800-frame timeline is unavailable.')
    old_strength=float(strength.Get())
    if not 0.05<=old_strength<=0.7:raise RuntimeError('The ocean strength is outside the expected range.')
    snapshots=[]
    for a in attrs:
        keys=[(t,a.Get(Usd.TimeCode(t))) for t in a.GetTimeSamples()]
        sampled=[float(a.Get(Usd.TimeCode(t))) for t in range(0,801,20)]
        low,high=min(sampled),max(sampled)
        if low>=0 or high<=0 or high-low<0.0001 or max(abs(low),abs(high))>0.5:
            raise RuntimeError('The wave animation is not the expected gentle oscillation.')
        snapshots.append((a,keys,(low+high)*.5,(high-low)*.5))
    wash=stage.GetPrimAtPath(WASH);impact=stage.GetPrimAtPath(IMPACT)
    visible=[]
    for prim in (wash,impact):
        if prim and prim.IsA(UsdGeom.Imageable):
            attr=UsdGeom.Imageable(prim).GetVisibilityAttr()
            visible.append((attr,attr.Get(),attr.HasAuthoredValueOpinion()))
    try:
        for attr,_,_ in visible:attr.Set(UsdGeom.Tokens.invisible)
        # Original water completed 2.5 gentle cycles over 800 frames. Three
        # cycles increase speed by 20%, and the slightly larger amplitude and
        # wave strength make movement visible while preserving a calm scene.
        for a,keys,center,amplitude in snapshots:
            for t,_ in keys:a.ClearAtTime(Usd.TimeCode(t))
            for t in range(0,801,20):
                value=center+amplitude*1.2*math.sin(2*math.pi*3*t/800.)
                a.Set(value,Usd.TimeCode(t))
        strength.Set(old_strength*1.15)
        shader.SetCustomDataByKey(MARK,True)
        print('Rock-edge wash hidden; ocean motion increased by about 20%.')
        print('Wave strength:',old_strength,'->',float(strength.Get()),'; scene not saved.')
    except Exception:
        for a,keys,_,_ in snapshots:
            for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
            for t,value in keys:a.Set(value,Usd.TimeCode(t))
        strength.Set(old_strength)
        for attr,value,authored in visible:
            if authored:attr.Set(value)
            else:attr.Clear()
        shader.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.timeline,omni.usd
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
