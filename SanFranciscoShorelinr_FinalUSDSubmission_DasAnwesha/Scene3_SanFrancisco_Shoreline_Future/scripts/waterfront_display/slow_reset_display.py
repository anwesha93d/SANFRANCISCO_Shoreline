"""Guarded reference swap for the slowed sea-level display.

This module does not modify a stage on import.  The caller preflights before
any other mutations and may restore the exact reference opinion after failure.
"""
import os
from pxr import Sdf, Usd

FOLDER = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display'
OLD = os.path.join(FOLDER, 'Sea_Level_2030_2100_Display_Graph.usdc')
NEW = os.path.join(FOLDER, 'Sea_Level_2030_2100_Display_Slow_Reset.usdc')
PATH = Sdf.Path('/SeaLevelDisplay_Installed')

def _norm(path):
    return os.path.normcase(os.path.normpath(path.replace('/', os.sep)))

def _mapping(frame):
    if frame <= 1400: return frame / 2.0
    if frame <= 1520: return 700.0
    return 700.0 * (1940.0-frame) / 420.0

def _attrs(source):
    base = source.GetDefaultPrim().GetPath()
    for prim in source.Traverse():
        for attr in prim.GetAttributes():
            if attr.GetTimeSamples():
                yield prim.GetPath().ReplacePrefix(base, PATH), attr

def preflight_display(stage):
    if not stage or not os.path.isfile(OLD) or not os.path.isfile(NEW):
        raise RuntimeError('Display files or open stage missing; no changes made.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Root layer must be editable; no changes made.')
    if abs(stage.GetTimeCodesPerSecond()-60.0)>1e-6:
        raise RuntimeError('Expected 60 time codes per second; no changes made.')
    display=stage.GetPrimAtPath(PATH)
    spec=layer.GetPrimAtPath(PATH)
    refs=display.GetMetadata('references') if display else None
    items=list(refs.GetAppliedItems()) if refs else []
    if not display or not spec or not spec.HasInfo('references') or len(items)!=1 or _norm(items[0].assetPath)!=_norm(OLD):
        raise RuntimeError('Display reference differs from the expected graph asset; no changes made.')
    if items[0].layerOffset != Sdf.LayerOffset():
        raise RuntimeError('Display reference has a time offset; no changes made.')
    source=Usd.Stage.Open(OLD)
    target=Usd.Stage.Open(NEW)
    if not source or not target or not source.GetDefaultPrim() or not target.GetDefaultPrim():
        raise RuntimeError('Display asset could not be opened; no changes made.')
    if abs(source.GetTimeCodesPerSecond()-60)>1e-6 or abs(target.GetTimeCodesPerSecond()-60)>1e-6:
        raise RuntimeError('Display asset time codes differ; no changes made.')
    # Prevent losing a deliberate, stronger authored value on any animated
    # display input; only the original referenced samples may be retimed.
    local_layers=list(stage.GetLayerStack())
    count=0
    for path, src_attr in _attrs(source):
        p=stage.GetPrimAtPath(path)
        a=p.GetAttribute(src_attr.GetName()) if p else None
        if not a:
            raise RuntimeError('Display animation missing: '+str(path)+'.'+str(src_attr.GetName()))
        for opinion in a.GetPropertyStack():
            if opinion.layer in local_layers and (opinion.HasInfo('default') or opinion.layer.ListTimeSamplesForPath(opinion.path)):
                raise RuntimeError('A stronger layer edits display animation: '+str(a.GetPath()))
        if list(a.GetTimeSamples()) != list(src_attr.GetTimeSamples()):
            raise RuntimeError('Display animation timing differs: '+str(a.GetPath()))
        for t in (0, 200, 350, 700):
            if a.Get(Usd.TimeCode(t)) != src_attr.Get(Usd.TimeCode(t)):
                raise RuntimeError('Display value differs: '+str(a.GetPath()))
        count+=1
    if count < 50:
        raise RuntimeError('Expected animated display inputs were not found.')
    return {'root':layer,'old_reference_opinion':spec.GetInfo('references'),'source':source}

def restore_display(stage, plan):
    spec=plan['root'].GetPrimAtPath(PATH)
    if not spec:
        raise RuntimeError('Cannot restore missing display reference spec.')
    spec.SetInfo('references',plan['old_reference_opinion'])

def apply_display(stage, plan):
    display=stage.GetPrimAtPath(PATH)
    try:
        if not display.GetReferences().SetReferences([Sdf.Reference(NEW.replace('\\','/'))]):
            raise RuntimeError('Could not reference the retimed display.')
        for path, src_attr in _attrs(plan['source']):
            p=stage.GetPrimAtPath(path)
            a=p.GetAttribute(src_attr.GetName()) if p else None
            if not a:
                raise RuntimeError('Retimed display input missing: '+str(path))
            for t in (0,400,1400,1520,1730,1940):
                if a.Get(Usd.TimeCode(t)) != src_attr.Get(Usd.TimeCode(_mapping(t))):
                    raise RuntimeError('Retimed display value mismatch: '+str(a.GetPath())+' frame '+str(t))
    except Exception:
        restore_display(stage,plan)
        raise
    print('Display readout, graph and gauge retimed; mount and position untouched.')
