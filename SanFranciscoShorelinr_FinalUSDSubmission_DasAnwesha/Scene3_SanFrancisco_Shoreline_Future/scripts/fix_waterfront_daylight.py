"""Install a moderate outdoor sky for the open waterfront stage.

Run in Composer with playback paused. The existing sky and sun are edited
in place, the unresolved imported dome is hidden, and no animation is edited.
All stage edits are reversible on failure; this script does not save.
"""
from pathlib import Path
from pxr import Sdf, Usd, UsdGeom, UsdLux

SKY_PATH = Sdf.Path('/Environment/Sky')
SUN_PATH = Sdf.Path('/Environment/DistantLight')
OLD_DOME = Sdf.Path('/World/Waterfront_Reference_Models/env_light')
SKY_FILE = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\textures\kloppenheim_03_puresky_1k.hdr')
MARKER = 'userProperties:waterfrontDaylight20261122'

def _no_session_default(stage, attr):
    if attr.GetTimeSamples():
        raise RuntimeError('A lighting property is animated: '+str(attr.GetPath()))
    for item in attr.GetPropertyStack():
        if item.layer == stage.GetSessionLayer() and item.HasInfo('default'):
            raise RuntimeError('A session override controls '+str(attr.GetPath()))

def _animation_snapshot(stage):
    names=(('/World/Water','xformOp:translate'),
           ('/World/Golden_Gate_Bridge_Connected','xformOp:translate'),
           ('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'))
    records=[]
    for path,name in names:
        p=stage.GetPrimAtPath(path); a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Expected scene animation missing: '+path)
        ts=a.GetTimeSamples()
        records.append((str(a.GetPath()),tuple(ts),tuple(a.Get(Usd.TimeCode(t)) for t in ts)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),records)

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront scene.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if not SKY_FILE.is_file() or SKY_FILE.stat().st_size<100000:
        raise RuntimeError('The new daylight sky texture is unavailable: '+str(SKY_FILE))
    sky=stage.GetPrimAtPath(SKY_PATH); sun=stage.GetPrimAtPath(SUN_PATH); old=stage.GetPrimAtPath(OLD_DOME)
    if not sky or not sky.IsA(UsdLux.DomeLight) or not sun or not sun.IsA(UsdLux.DistantLight) or not old or not old.IsA(UsdLux.DomeLight):
        raise RuntimeError('Expected original scene lights are missing.')
    if sky.GetAttribute(MARKER): raise RuntimeError('This daylight adjustment is already applied.')
    tex=sky.GetAttribute('inputs:texture:file'); fmt=sky.GetAttribute('inputs:texture:format')
    sunexp=sun.GetAttribute('inputs:exposure'); visibility=UsdGeom.Imageable(old).GetVisibilityAttr()
    for a in (tex,fmt,sunexp,visibility):
        if not a: raise RuntimeError('Expected light property missing.')
        _no_session_default(stage,a)
    oldtex=tex.Get(); oldexp=sunexp.Get()
    if not oldtex or 'carlight_512x256.hdr' not in oldtex.path.lower():
        raise RuntimeError('Sky texture differs from the original studio setup; no changes made.')
    if oldexp is None or abs(float(oldexp)-10)>1e-6:
        raise RuntimeError('Sun exposure differs from the original setup; no changes made.')
    # Do not hide a different, working lighting setup under this path.
    previous=old.GetAttribute('inputs:texture:file')
    oldasset=previous.Get() if previous else None
    if not oldasset or 'color_0c0c0c.exr' not in oldasset.path.lower() or oldasset.resolvedPath:
        raise RuntimeError('The secondary dome is not the expected unresolved texture.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'sky':sky,'tex':tex,'fmt':fmt,'sunexp':sunexp,
            'old':old,'animation':_animation_snapshot(stage)}

def apply(stage,plan):
    if plan['stage']!=stage or stage.GetPrimAtPath(SKY_PATH).GetAttribute(MARKER):
        raise RuntimeError('Scene changed after the lighting check.')
    try:
        path=str(SKY_FILE).replace('\\','/')
        if not plan['tex'].Set(Sdf.AssetPath(path)) or not plan['fmt'].Set('latlong'):
            raise RuntimeError('Could not set the daylight sky texture.')
        if not plan['tex'].Get().resolvedPath:
            raise RuntimeError('The daylight texture does not resolve.')
        if not plan['sunexp'].Set(9.0): raise RuntimeError('Could not adjust the directional sun.')
        UsdGeom.Imageable(plan['old']).MakeInvisible()
        if UsdGeom.Imageable(plan['old']).ComputeVisibility(0)!=UsdGeom.Tokens.invisible:
            raise RuntimeError('The unresolved secondary dome remains visible.')
        if not plan['sky'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not mark the lighting change.')
        if _animation_snapshot(stage)!=plan['animation']:
            raise RuntimeError('Waterfront animation or timeline changed unexpectedly.')
    except Exception as error:
        if not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
            raise RuntimeError('Could not restore the stage. Do not save.') from error
        raise RuntimeError('Lighting update failed; previous scene edits restored. '+str(error)) from error
    print('Daylight sky installed, directional sunlight moderated; inspect the result in Stage Lights mode.')
    print('Scene animations and timeline are unchanged. The stage has not been saved.')

if __name__=='__main__':
    import omni.usd, omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    stage=omni.usd.get_context().get_stage(); apply(stage,preflight(stage))
