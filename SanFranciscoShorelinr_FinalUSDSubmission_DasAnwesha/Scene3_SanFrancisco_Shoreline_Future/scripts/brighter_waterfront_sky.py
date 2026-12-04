"""Preview a bluer, modestly brighter daytime sky in the waterfront scene.

Importing is read-only. A coordinator runs preflight/apply/rollback. No
animations, playback settings or renderer settings are changed.
"""
from pathlib import Path
from pxr import Sdf, Usd, UsdGeom, UsdLux

SKY=Sdf.Path('/Environment/Sky')
SUN=Sdf.Path('/Environment/DistantLight')
HDR=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\textures\kloppenheim_05_puresky_1k.hdr')
MARKER='userProperties:brighterBlueDaylight20261122'

def _animation(stage):
    paths=(('/World/Water','xformOp:translate'),('/World/Golden_Gate_Bridge_Connected','xformOp:translate'),('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'))
    records=[]
    for path,name in paths:
        p=stage.GetPrimAtPath(path); a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Expected animation is missing: '+path)
        times=a.GetTimeSamples()
        records.append((str(a.GetPath()),tuple(times),tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),tuple(records))

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront stage first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront scene.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if not HDR.is_file() or HDR.stat().st_size<100000:
        raise RuntimeError('The brighter daytime sky texture is missing.')
    sky=stage.GetPrimAtPath(SKY);sun=stage.GetPrimAtPath(SUN)
    if not sky or not sky.IsA(UsdLux.DomeLight) or not sun or not sun.IsA(UsdLux.DistantLight):
        raise RuntimeError('Expected existing sky or sun is missing.')
    if sky.GetAttribute(MARKER): raise RuntimeError('This brighter daylight update is already installed.')
    tex=sky.GetAttribute('inputs:texture:file');fmt=sky.GetAttribute('inputs:texture:format')
    skyexp=sky.GetAttribute('inputs:exposure');sunexp=sun.GetAttribute('inputs:exposure')
    for a in (tex,fmt,skyexp,sunexp):
        if not a or a.GetTimeSamples(): raise RuntimeError('Unexpected animated lighting property.')
        for item in a.GetPropertyStack():
            if item.layer==stage.GetSessionLayer() and item.HasInfo('default'):
                raise RuntimeError('A session override controls '+str(a.GetPath()))
    asset=tex.Get();se=skyexp.Get();de=sunexp.Get()
    if not asset or 'kloppenheim_03_puresky_1k.hdr' not in asset.path.lower() or abs(float(se)-9)>1e-6 or abs(float(de)-9)>1e-6:
        raise RuntimeError('The current lighting differs from the last daylight preview; no changes made.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'sky':sky,'tex':tex,'fmt':fmt,'skyexp':skyexp,'sunexp':sunexp,'animation':_animation(stage)}

def rollback(stage,plan):
    if plan.get('stage')!=stage or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore stage. Do not save.')

def apply(stage,plan):
    if plan.get('stage')!=stage or stage.GetPrimAtPath(SKY).GetAttribute(MARKER):
        raise RuntimeError('The scene changed after the lighting check.')
    try:
        if not plan['tex'].Set(Sdf.AssetPath(str(HDR).replace('\\','/'))) or not plan['fmt'].Set('latlong'):
            raise RuntimeError('Could not set the bluer sky.')
        if not plan['tex'].Get().resolvedPath: raise RuntimeError('The new sky does not resolve.')
        if not plan['skyexp'].Set(9.3) or not plan['sunexp'].Set(9.25):
            raise RuntimeError('Could not balance the daylight.')
        if not plan['sky'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not record the daylight update.')
        if _animation(stage)!=plan['animation']:
            raise RuntimeError('Waterfront animation or timeline changed unexpectedly.')
    except Exception:
        rollback(stage,plan)
        raise
    print('Bluer daytime sky prepared; moderate light balance applied. Review in Composer Stage Lights.')
