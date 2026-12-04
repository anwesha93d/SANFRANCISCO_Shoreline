"""Retime the water, overlook and connector; independent of the display.

Imported by a coordinator. preflight is read-only; apply does not save.
The 2030-2100 rise doubles in duration, holds for two seconds, and visually
rewinds through the same data points over seven seconds at 60 timecodes/sec.
"""
from collections import Counter
import re
from pxr import Gf, Usd, UsdGeom

OLD_TIMES = [float(i) for i in range(0, 701, 100)]
RISE_TIMES = [t * 2.0 for t in OLD_TIMES]
HOLD_END = 1520.0
END = 1940.0
RETURN_TIMES = [HOLD_END + (700.0 - t) * 0.6 for t in reversed(OLD_TIMES[:-1])]
NEW_TIMES = RISE_TIMES + [HOLD_END] + RETURN_TIMES
RISE_CM = [0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]
FAMILIES = {
    'MOVING_overlook_deck':1, 'MOVING_column_sleeve':4,
    'MOVING_telescoping_rod':4, 'MOVING_lower_collar':4,
    'MOVING_upper_collar':4, 'Bench_back':2, 'Bench_leg':4,
    'Bench_seat':2, 'Planter':2, 'Plant_leaves':30,
    'Overlook_edge_fascia':2, 'Overlook_end_post':7,
    'Overlook_end_rail':3, 'Overlook_rail':6, 'Overlook_rail_post':26,
    'Overlook_stone_paving':1, 'Paver_joint':22, 'Under_deck_crossbeam':5,
    'Access_edge_post':4, 'Entry_edge':6,
}
WALKWAY = {'SEPARATE_connection_deck':1, 'Connection_guardrail':6,
           'Connection_post':6, 'Connection_end_plate':1, 'Concept_hinge':1}

def _family(prim):
    return re.sub(r'_\d+$', '', prim.GetName())

def _read(stage, prim, name):
    attr = prim.GetAttribute(name)
    if not attr or attr.GetTimeSamples() != OLD_TIMES:
        raise RuntimeError('Unexpected timeline keys: ' + str(prim.GetPath()) + '.' + name)
    stack = attr.GetPropertyStack()
    if not stack or stack[0].layer != stage.GetRootLayer():
        raise RuntimeError('A stronger layer controls ' + str(attr.GetPath()))
    values = [attr.Get(Usd.TimeCode(t)) for t in OLD_TIMES]
    if any(v is None for v in values):
        raise RuntimeError('Cannot read animation values: ' + str(attr.GetPath()))
    root = stage.GetRootLayer()
    original = [root.QueryTimeSample(attr.GetPath(), t) for t in OLD_TIMES]
    if any(v is None for v in original):
        raise RuntimeError('Root animation samples missing: ' + str(attr.GetPath()))
    return (attr, values, original)

def preflight(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-0.01) > 1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60.0)>1e-8 or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:
        raise RuntimeError('Expected 60 timecodes per second and linear interpolation.')
    water = stage.GetPrimAtPath('/World/Water')
    ref = stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
    if not water or not ref or not ref.IsLoaded():
        raise RuntimeError('Water or the waterfront reference is missing.')
    oldnode = stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode')
    if oldnode and oldnode.IsActive():
        raise RuntimeError('The older water curve is active; inspect it before retiming.')
    entries = [_read(stage, water, 'xformOp:translate')]
    vals = entries[0][1]
    for value,rise in zip(vals,RISE_CM):
        if abs(value[1]-vals[0][1]-rise)>0.001 or abs(value[0]-vals[0][0])>1e-5 or abs(value[2]-vals[0][2])>1e-5:
            raise RuntimeError('Water data differs from the expected 2030–2100 scenario.')
    counts, walkway_counts = Counter(), Counter()
    for prim in ref.GetChildren():
        family = _family(prim)
        if family in FAMILIES:
            entries.append(_read(stage, prim, 'xformOp:translate'))
            counts[family] += 1
        if family in WALKWAY:
            entries.append(_read(stage, prim, 'xformOp:transform:waterfrontWalkwayMotion'))
            walkway_counts[family] += 1
    if dict(counts) != FAMILIES or dict(walkway_counts) != WALKWAY:
        raise RuntimeError('Platform or walkway parts differ from the expected scene: %s / %s' % (dict(counts), dict(walkway_counts)))
    deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    mounted = stage.GetPrimAtPath(deck.GetPath().AppendChild('MountedDeckLights')) if deck else None
    if not mounted:
        raise RuntimeError('Deck-mounted light group missing; check lamp setup first.')
    for suffix in ('','_01','_02','_03'):
        lamp = stage.GetPrimAtPath(mounted.GetPath().AppendChild('__TierPathLight' + suffix))
        if not lamp or not lamp.IsActive():
            raise RuntimeError('Deck-mounted fixture missing or inactive: ' + suffix)
        if any(op.GetAttr().GetTimeSamples() for op in UsdGeom.Xformable(lamp).GetOrderedXformOps()):
            raise RuntimeError('Mounted lamp has additional animation: ' + str(lamp.GetPath()))
    return {'stage': stage, 'entries': entries, 'applied': False}

def _restore(plan):
    for attr, values, original in plan['entries']:
        for t in sorted(set(OLD_TIMES+NEW_TIMES)):
            attr.ClearAtTime(Usd.TimeCode(t))
        for t,v in zip(OLD_TIMES,original):
            if not attr.Set(v, Usd.TimeCode(t)):
                raise RuntimeError('Could not restore ' + str(attr.GetPath()))
    plan['applied'] = False

def apply(stage, plan):
    if plan.get('stage') != stage or plan.get('applied'):
        raise RuntimeError('Invalid or already applied platform retime plan.')
    try:
        for attr, values, original in plan['entries']:
            for t in OLD_TIMES:
                attr.ClearAtTime(Usd.TimeCode(t))
            new_values = values + [values[-1]] + list(reversed(values[:-1]))
            for t,v in zip(NEW_TIMES,new_values):
                if not attr.Set(v, Usd.TimeCode(t)):
                    raise RuntimeError('Could not retime ' + str(attr.GetPath()))
        for attr, values, original in plan['entries']:
            if attr.GetTimeSamples() != NEW_TIMES:
                raise RuntimeError('Retime verification failed: ' + str(attr.GetPath()))
            for t,v in [(0,values[0]), (1400,values[-1]), (1520,values[-1]), (1940,values[0])]:
                if attr.Get(Usd.TimeCode(t)) != v:
                    raise RuntimeError('Retime value mismatch: ' + str(attr.GetPath()))
        plan['applied'] = True
    except Exception:
        _restore(plan)
        raise
    print('Retimed %s water, platform and walkway attributes.' % len(plan['entries']))

def rollback(stage, plan):
    if plan.get('stage') != stage or not plan.get('applied'):
        raise RuntimeError('No platform retime to restore.')
    _restore(plan)
