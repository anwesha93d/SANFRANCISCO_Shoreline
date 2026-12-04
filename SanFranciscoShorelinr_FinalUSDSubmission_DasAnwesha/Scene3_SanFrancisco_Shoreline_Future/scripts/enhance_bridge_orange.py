"""Increase bridge contrast using its existing steel material.

Only a non-emissive diffuse-color override is authored in the editable root
layer; the source asset, camera, objects, and all animation remain unchanged.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
SHADER=BRIDGE.AppendPath('Materials/steel/Shader')
MARKER='userProperties:bridgeOrangeContrast20261122'
NEW_COLOR=Gf.Vec3f(.84,.22,.11)

def _snapshot(stage):
    result=[]
    for path,name in ((BRIDGE,'xformOp:translate'),(Sdf.Path('/World/Water'),'xformOp:translate'),
        (Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck'),'xformOp:translate'),
        (Sdf.Path('/SeaLevelDisplay_Installed'),'xformOp:translate:displayPlacement')):
        p=stage.GetPrimAtPath(path);a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Expected waterfront property is missing: '+str(path))
        times=a.GetTimeSamples()
        result.append((str(a.GetPath()),tuple(times),a.Get(),tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),tuple(result))

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront scene.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    bridge=stage.GetPrimAtPath(BRIDGE);shader=stage.GetPrimAtPath(SHADER)
    if not bridge or not bridge.IsLoaded() or not shader or not shader.IsA(UsdShade.Shader):
        raise RuntimeError('The loaded Golden Gate Bridge material is missing.')
    if bridge.GetAttribute(MARKER): raise RuntimeError('Bridge contrast is already adjusted.')
    if shader.GetAttribute('info:id').Get()!='UsdPreviewSurface':
        raise RuntimeError('The bridge material differs from expected.')
    color=shader.GetAttribute('inputs:diffuseColor')
    if not color or color.GetTimeSamples() or color.GetConnections():
        raise RuntimeError('The bridge steel color is animated or connected.')
    for spec in color.GetPropertyStack():
        if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'):
            raise RuntimeError('A session override controls the bridge color.')
    existing=color.Get()
    if existing is None or any(abs(existing[i]-v)>.005 for i,v in enumerate((.66,.16,.10))):
        raise RuntimeError('Bridge steel color differs from the expected original.')
    mesh=stage.GetPrimAtPath(BRIDGE.AppendChild('steel'))
    mat,_=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial() if mesh else (None,None)
    if not mat or mat.GetPath()!=BRIDGE.AppendPath('Materials/steel'):
        raise RuntimeError('Bridge steel material binding differs from expected.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'bridge':bridge,'color':color,'animation':_snapshot(stage)}

def rollback(stage,plan):
    if plan.get('stage')!=stage or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the scene. Do not save.')

def apply(stage,plan):
    if plan.get('stage')!=stage or stage.GetPrimAtPath(BRIDGE).GetAttribute(MARKER):
        raise RuntimeError('The bridge or scene changed after the check.')
    try:
        if not plan['color'].Set(NEW_COLOR): raise RuntimeError('Could not update bridge steel color.')
        if not plan['bridge'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not record the bridge change.')
        if _snapshot(stage)!=plan['animation']: raise RuntimeError('Waterfront placement or animation changed.')
    except Exception:
        rollback(stage,plan)
        raise
    print('Bridge steel brightened with a non-emissive orange; placement and animation unchanged.')
