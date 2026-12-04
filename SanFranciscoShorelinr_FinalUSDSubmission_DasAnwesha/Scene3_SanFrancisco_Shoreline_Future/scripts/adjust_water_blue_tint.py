"""Gently shift the existing NVIDIA ocean material toward blue.

This changes only its documented water_tint parameter; it does not replace the
material, edit the sea level animation, or change the procedural wave motion.
Use inside the open Composer stage and visually verify the RTX result.
"""
from pxr import Sdf, Usd, UsdShade

SHADER = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MATERIAL = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves')
WATER = Sdf.Path('/World/Water')
MARKER = 'userProperties:blueWaterTint20261122'
BLUE_TINT = 0.72

def _animation(stage):
    out=[]
    for path,name in ((str(WATER),'xformOp:translate'),(str(SHADER),'inputs:level_progressive_v_motion'),
        ('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'),
        ('/World/Golden_Gate_Bridge_Connected','xformOp:translate')):
        prim=stage.GetPrimAtPath(path); attr=prim.GetAttribute(name) if prim else None
        if not attr: raise RuntimeError('Expected animation is unavailable: '+path+'.'+name)
        times=attr.GetTimeSamples();out.append((path,name,tuple(times),tuple(attr.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),out)

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront timeline at 60 fps.')
    p=stage.GetPrimAtPath(SHADER); water=stage.GetPrimAtPath(WATER)
    if not p or not water or not p.IsA(UsdShade.Shader):
        raise RuntimeError('Expected ocean material or water is missing.')
    material,_=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()
    if not material or material.GetPath()!=MATERIAL:
        raise RuntimeError('Water uses a different material; no tint was changed.')
    source=p.GetAttribute('info:mdl:sourceAsset'); v=source.Get() if source else None
    if not v or 'water_blue_ocean_perlinwaves.mdl' not in v.path.lower():
        raise RuntimeError('The ocean shader differs from the expected NVIDIA material.')
    if p.GetAttribute(MARKER): raise RuntimeError('This water tint is already applied.')
    a=p.GetAttribute('inputs:water_tint')
    if a and (a.GetTimeSamples() or a.HasAuthoredValueOpinion() or a.GetConnections()):
        raise RuntimeError('Water tint already has an authored or animated value; no changes made.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'shader':p,'animation':_animation(stage)}

def rollback(stage,plan):
    root=plan['root']
    if stage!=plan['stage'] or not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the scene. Do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(SHADER).GetAttribute(MARKER):
        raise RuntimeError('Scene changed after the water check.')
    try:
        shader=UsdShade.Shader(plan['shader'])
        if not shader.CreateInput('water_tint',Sdf.ValueTypeNames.Float).Set(BLUE_TINT):
            raise RuntimeError('Could not set the water color.')
        if not plan['shader'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not record the water adjustment.')
        if _animation(stage)!=plan['animation']:
            raise RuntimeError('An existing animation or timeline changed unexpectedly.')
    except Exception:
        rollback(stage,plan)
        raise
    print('Water tint shifted toward blue; water and wave animation remain unchanged.')
