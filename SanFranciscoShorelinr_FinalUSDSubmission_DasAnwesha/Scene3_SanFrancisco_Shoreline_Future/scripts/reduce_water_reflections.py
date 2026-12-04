"""Soften the existing animated water's perfect-specular reflections.

The local MDL is derived from NVIDIA's original ocean sample, retaining its
license, appearance controls and animated procedural waves. Only the surface
BSDF was changed to a moderately rough GGX model. This module does not save.
"""
from pathlib import Path
from pxr import Sdf, Usd, UsdShade

SHADER = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MATERIAL = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves')
WATER = Sdf.Path('/World/Water')
LOCAL_MDL = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\water_material\Water_Soft_Reflection.mdl')
MARKER = 'userProperties:softWaterReflections20261122'

def validate_in_composer():
    """Ask the running Kit material system to load the MDL before edits.

    This checks module syntax and imports; a viewport check is still needed
    for rendered appearance and full renderer compatibility.
    """
    try:
        import omni.mdl.neuraylib
        loader=omni.mdl.neuraylib.get_neuraylib()
        if not loader: raise RuntimeError('Material compiler is unavailable.')
        module=loader.createMdlModule(LOCAL_MDL.as_uri())
        try:
            if not module or not module.valid():
                raise RuntimeError('The softened water material could not be compiled in Composer.')
        finally:
            if module: loader.destroyMdlModule(module)
    except ImportError as error:
        raise RuntimeError('The Composer material compiler is unavailable; no scene changes made.') from error

def _animation(stage):
    records=[]
    for path,name in ((str(WATER),'xformOp:translate'),(str(SHADER),'inputs:level_progressive_v_motion'),
            ('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'),
            ('/World/Golden_Gate_Bridge_Connected','xformOp:translate')):
        prim=stage.GetPrimAtPath(path); attr=prim.GetAttribute(name) if prim else None
        if not attr: raise RuntimeError('Expected animation is unavailable: '+path+'.'+name)
        times=attr.GetTimeSamples()
        records.append((path,name,tuple(times),tuple(attr.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),records)

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline at 60 fps.')
    if not LOCAL_MDL.is_file(): raise RuntimeError('The softened water material is missing.')
    text=LOCAL_MDL.read_text(encoding='utf-8')
    expected='::df::microfacet_ggx_smith_bsdf(roughness_u: 0.18f, roughness_v: 0.18f, tint: color(1.f), mode: ::df::scatter_reflect_transmit)'
    if (expected not in text or 'Copyright 2024 NVIDIA Corporation' not in text
            or 'export material Water_Blue_Ocean_Perlinwaves(' not in text):
        raise RuntimeError('The softened water material does not match the expected file.')
    p=stage.GetPrimAtPath(SHADER);water=stage.GetPrimAtPath(WATER)
    if not p or not p.IsA(UsdShade.Shader) or not water:
        raise RuntimeError('Expected ocean material or water is missing.')
    bound,_=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()
    if not bound or bound.GetPath()!=MATERIAL:
        raise RuntimeError('The water uses a different material; no change made.')
    source=p.GetAttribute('info:mdl:sourceAsset'); sub=p.GetAttribute('info:mdl:sourceAsset:subIdentifier')
    asset=source.Get() if source else None
    if not asset or 'water_blue_ocean_perlinwaves.mdl' not in asset.path.lower() or not sub or sub.Get()!='Water_Blue_Ocean_Perlinwaves':
        raise RuntimeError('The ocean shader differs from the expected NVIDIA material.')
    if source.GetTimeSamples() or source.GetConnections():
        raise RuntimeError('The water material source is animated or connected.')
    for spec in source.GetPropertyStack():
        if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'):
            raise RuntimeError('A stronger session layer controls the water material.')
    if p.GetAttribute(MARKER): raise RuntimeError('The softened water is already applied.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'shader':p,
            'source':source,'animation':_animation(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the scene. Do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(SHADER).GetAttribute(MARKER):
        raise RuntimeError('The water changed after the check.')
    try:
        if not plan['source'].Set(Sdf.AssetPath(str(LOCAL_MDL).replace('\\','/'))):
            raise RuntimeError('Could not assign the softened water material.')
        if not plan['source'].Get().resolvedPath:
            raise RuntimeError('The softened water material does not resolve.')
        if not plan['shader'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not record the water adjustment.')
        if _animation(stage)!=plan['animation']:
            raise RuntimeError('An existing animation or timeline changed unexpectedly.')
    except Exception:
        rollback(stage,plan)
        raise
    print('Softened ocean surface prepared; waves and water rise remain unchanged.')
