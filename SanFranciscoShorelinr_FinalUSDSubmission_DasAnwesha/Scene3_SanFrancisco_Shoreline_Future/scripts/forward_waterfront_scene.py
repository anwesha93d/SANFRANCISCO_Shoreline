"""Remove only the presentation rewind from the waterfront animation.

Imported by a coordinator. The caller controls the display and timeline end.
All changes are root-layer time samples; the source assets are not edited.
"""
import importlib.util
from pathlib import Path
from collections import Counter
from pxr import Gf, Usd, UsdGeom

_FILE = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retime_waterfront_scene.py')
_spec = importlib.util.spec_from_file_location('original_waterfront_timing', str(_FILE))
_original = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_original)

OLD_TIMES = [float(t) for t in _original.NEW_TIMES]
FORWARD_TIMES = [t for t in OLD_TIMES if t <= 1520.0]
RETURN_TIMES = [t for t in OLD_TIMES if t > 1520.0]
RISE_CM = _original.RISE_CM

def _read(stage, prim, name):
    attr = prim.GetAttribute(name)
    root = stage.GetRootLayer()
    if not attr or attr.GetTimeSamples() != OLD_TIMES:
        raise RuntimeError('Unexpected animation keys: %s.%s' % (prim.GetPath(), name))
    stack = attr.GetPropertyStack()
    if not stack or stack[0].layer != root or root.ListTimeSamplesForPath(attr.GetPath()) != OLD_TIMES:
        raise RuntimeError('Animation is not wholly controlled by the root layer: ' + str(attr.GetPath()))
    values = [attr.Get(Usd.TimeCode(t)) for t in OLD_TIMES]
    authored = [root.QueryTimeSample(attr.GetPath(), t) for t in RETURN_TIMES]
    if any(v is None for v in values + authored):
        raise RuntimeError('Cannot read animation values: ' + str(attr.GetPath()))
    if values[8] != values[7] or values[9:] != list(reversed(values[:7])):
        raise RuntimeError('The return animation differs from the expected original: ' + str(attr.GetPath()))
    return {'attr':attr, 'restore':authored, 'forward':values[:9]}

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('The editable root layer must be selected.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60.) > 1e-8 or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:
        raise RuntimeError('Expected 60 time codes/sec and linear interpolation.')
    ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
    water=stage.GetPrimAtPath('/World/Water')
    deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    if not ref or not ref.IsLoaded() or not water or not deck:
        raise RuntimeError('The loaded waterfront, deck or water is missing.')
    oldnode=stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode')
    if oldnode and oldnode.IsActive():
        raise RuntimeError('The older water curve is active; inspect it first.')
    entries=[_read(stage,water,'xformOp:translate')]
    vals=entries[0]['forward']
    for i,rise in enumerate(RISE_CM):
        value=vals[i]
        if abs(value[1]-vals[0][1]-rise)>.001 or abs(value[0]-vals[0][0])>1e-5 or abs(value[2]-vals[0][2])>1e-5:
            raise RuntimeError('Water samples differ from the expected data at %s.' % FORWARD_TIMES[i])
    counts=Counter();walkway_counts=Counter()
    for prim in ref.GetChildren():
        family=_original._family(prim)
        if family in _original.FAMILIES:
            entries.append(_read(stage,prim,'xformOp:translate'));counts[family]+=1
        if family in _original.WALKWAY:
            entries.append(_read(stage,prim,'xformOp:transform:waterfrontWalkwayMotion'));walkway_counts[family]+=1
    if dict(counts)!=_original.FAMILIES or dict(walkway_counts)!=_original.WALKWAY:
        raise RuntimeError('Platform or walkway parts differ from expected: %s / %s' % (dict(counts),dict(walkway_counts)))
    mounted=stage.GetPrimAtPath(deck.GetPath().AppendChild('MountedDeckLights'))
    if not mounted: raise RuntimeError('Deck-mounted lamps are missing.')
    for suffix in ('','_01','_02','_03'):
        lamp=stage.GetPrimAtPath(mounted.GetPath().AppendChild('__TierPathLight'+suffix))
        if not lamp or not lamp.IsActive(): raise RuntimeError('Mounted lamp missing or inactive: '+suffix)
        if any(op.GetAttr().GetTimeSamples() for op in UsdGeom.Xformable(lamp).GetOrderedXformOps()):
            raise RuntimeError('Mounted lamp has unexpected active transform animation.')
    return {'stage':stage,'entries':entries,'water':water,'deck':deck,'applied':False}

def _restore(plan):
    for entry in plan['entries']:
        for t,v in zip(RETURN_TIMES,entry['restore']):
            if not entry['attr'].Set(v,Usd.TimeCode(t)):
                raise RuntimeError('Cannot restore animation for '+str(entry['attr'].GetPath()))
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied'):
        raise RuntimeError('Invalid or already applied forward animation plan.')
    try:
        for entry in plan['entries']:
            for t in RETURN_TIMES: entry['attr'].ClearAtTime(Usd.TimeCode(t))
        for entry in plan['entries']:
            if entry['attr'].GetTimeSamples()!=FORWARD_TIMES:
                raise RuntimeError('Forward keys did not compose: '+str(entry['attr'].GetPath()))
            for t,v in zip(FORWARD_TIMES,entry['forward']):
                if entry['attr'].Get(Usd.TimeCode(t))!=v:
                    raise RuntimeError('Forward values changed: '+str(entry['attr'].GetPath()))
        attr=plan['water'].GetAttribute('xformOp:translate')
        previous=None
        base=attr.Get(0)
        c0=UsdGeom.XformCache(Usd.TimeCode(0))
        world_base=c0.GetLocalToWorldTransform(plan['deck']).ExtractTranslation()
        parent0=c0.GetLocalToWorldTransform(plan['water'].GetParent())
        for frame in range(1521):
            value=attr.Get(Usd.TimeCode(frame))
            if value is None or (previous is not None and value[1] < previous - 1e-5):
                raise RuntimeError('Water decreases at frame %s.' % frame)
            if frame>=1400 and abs(value[1]-base[1]-RISE_CM[-1])>.001:
                raise RuntimeError('Water does not hold at frame %s.' % frame)
            cache=UsdGeom.XformCache(Usd.TimeCode(frame))
            parent=cache.GetLocalToWorldTransform(plan['water'].GetParent())
            if any(abs(parent[i][j]-parent0[i][j])>1e-6 for i in range(4) for j in range(4)):
                raise RuntimeError('Water parent unexpectedly moves.')
            world_delta=cache.GetLocalToWorldTransform(plan['deck']).ExtractTranslation()-world_base
            expected=parent.TransformDir(Gf.Vec3d(value[0]-base[0],value[1]-base[1],value[2]-base[2]))
            if (world_delta-expected).GetLength()>.001:
                raise RuntimeError('Deck and water differ at frame %s.' % frame)
            previous=value[1]
        plan['applied']=True
    except Exception:
        _restore(plan)
        raise
    print('Removed the backward water, platform and walkway keys; verified all 1521 forward/hold frames.')

def rollback(stage,plan):
    if plan.get('stage')!=stage or not plan.get('applied'):
        raise RuntimeError('No forward animation to restore.')
    _restore(plan)
