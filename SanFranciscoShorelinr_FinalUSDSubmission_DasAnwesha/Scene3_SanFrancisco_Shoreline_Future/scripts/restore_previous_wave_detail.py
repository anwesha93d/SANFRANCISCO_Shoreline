"""Restore the original animated ocean surface after the soft-water preview.

This module only changes the water shader's source asset.  The locally stored
original NVIDIA sample keeps its license and original material definition.
Wave, tint, rise and timeline attributes remain as authored in the open stage.
"""
from pathlib import Path
from pxr import Sdf, Usd, UsdShade

SHADER = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MATERIAL = Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves')
WATER = Sdf.Path('/World/Water')
ORIGINAL = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\water_ocean_material_reference.mdl')
MARKER = 'userProperties:originalWaveSurfaceRestored20261122'


def validate_in_composer():
    """Check local MDL syntax and imports before modifying the stage."""
    try:
        import omni.mdl.neuraylib
        loader = omni.mdl.neuraylib.get_neuraylib()
        if not loader:
            raise RuntimeError('The Composer material compiler is unavailable.')
        module = loader.createMdlModule(ORIGINAL.as_uri())
        try:
            if not module or not module.valid():
                raise RuntimeError('The original water material could not be compiled in Composer.')
        finally:
            if module:
                loader.destroyMdlModule(module)
    except ImportError as error:
        raise RuntimeError('The Composer material compiler is unavailable; no scene changes made.') from error


def _snapshot(stage):
    """Preserve all water inputs plus the main waterfront animation keys."""
    shader = stage.GetPrimAtPath(SHADER)
    inputs = []
    for a in shader.GetAttributes():
        if not a.GetName().startswith('inputs:'):
            continue
        samples = tuple(a.GetTimeSamples())
        inputs.append((str(a.GetPath()), a.Get(Usd.TimeCode.Default()), samples,
                       tuple(a.Get(Usd.TimeCode(t)) for t in samples), tuple(a.GetConnections())))
    moving = []
    for path in (WATER, Sdf.Path('/World/Golden_Gate_Bridge_Connected'),
                 Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')):
        p = stage.GetPrimAtPath(path)
        a = p.GetAttribute('xformOp:translate') if p else None
        if not a:
            raise RuntimeError('Expected waterfront animation is unavailable: ' + str(path))
        times = tuple(a.GetTimeSamples())
        moving.append((str(a.GetPath()), times, tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(), stage.GetEndTimeCode(), stage.GetTimeCodesPerSecond(),
            tuple(inputs), tuple(moving))


def preflight(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(), stage.GetEndTimeCode(), stage.GetTimeCodesPerSecond()) != (0, 1240, 60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if not ORIGINAL.is_file():
        raise RuntimeError('The original local ocean material is missing.')
    text = ORIGINAL.read_text(encoding='utf-8')
    if ('Copyright 2024 NVIDIA Corporation' not in text or
        'export material Water_Blue_Ocean_Perlinwaves(' not in text or
        '::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")' not in text):
        raise RuntimeError('The original ocean material differs from the expected file.')
    shader = stage.GetPrimAtPath(SHADER)
    water = stage.GetPrimAtPath(WATER)
    if not shader or not shader.IsA(UsdShade.Shader) or not water:
        raise RuntimeError('The existing ocean material or water is missing.')
    bound, _ = UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()
    if not bound or bound.GetPath() != MATERIAL:
        raise RuntimeError('Water uses a different material.')
    source = shader.GetAttribute('info:mdl:sourceAsset')
    sub = shader.GetAttribute('info:mdl:sourceAsset:subIdentifier')
    v = source.Get() if source else None
    if not v or not v.path.lower().replace('\\', '/').endswith('/water_soft_reflection.mdl'):
        raise RuntimeError('Water does not use the previous softened material; no changes made.')
    if not sub or sub.Get() != 'Water_Blue_Ocean_Perlinwaves':
        raise RuntimeError('Unexpected ocean material definition.')
    if source.GetTimeSamples() or source.GetConnections():
        raise RuntimeError('Water material source is animated or connected.')
    for spec in source.GetPropertyStack():
        if spec.layer == stage.GetSessionLayer() and spec.HasInfo('default'):
            raise RuntimeError('A session override controls the water material.')
    if shader.GetAttribute(MARKER):
        raise RuntimeError('The previous wave appearance has already been restored.')
    return {'stage': stage, 'root': root, 'before': root.ExportToString(),
            'shader': shader, 'source': source, 'snapshot': _snapshot(stage)}


def rollback(stage, plan):
    if stage != plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString() != plan['before']:
        raise RuntimeError('Could not restore the previous scene. Do not save.')


def apply(stage, plan):
    if stage != plan['stage'] or stage.GetPrimAtPath(SHADER).GetAttribute(MARKER):
        raise RuntimeError('The water material changed after the check.')
    try:
        if not plan['source'].Set(Sdf.AssetPath(str(ORIGINAL).replace('\\', '/'))):
            raise RuntimeError('Could not restore the previous ocean surface.')
        if not plan['source'].Get().resolvedPath:
            raise RuntimeError('The restored ocean material does not resolve.')
        if not plan['shader'].CreateAttribute(MARKER, Sdf.ValueTypeNames.Bool, custom=True).Set(True):
            raise RuntimeError('Could not record the wave restoration.')
        if _snapshot(stage) != plan['snapshot']:
            raise RuntimeError('Water inputs or an existing animation changed unexpectedly.')
    except Exception:
        rollback(stage, plan)
        raise
    print('Restored the original wave surface; blue tint and existing animation are unchanged.')

