"""Lower the distant city and its adjoining rocky shore as one unit.

The open scene is edited for preview only; nothing is saved. The existing
animated water, bridge, promenade, people, and buoy remain untouched.
"""
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom

CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
LAND=CITY.AppendPath('ColoredWaterfront/CoastalLand')
BANK=CITY.AppendPath('ColoredWaterfront/RaisedCoastalBank')
GROUND=CITY.AppendPath('ColoredWaterfront/CityGrounding')
BUILDINGS=CITY.AppendPath('ColoredWaterfront/CityPlacement')
HILL=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
CONNECTOR=Sdf.Path('/Distant_Shore_Rock_Transition_20261123')
FINISH=Sdf.Path('/Distant_Shore_Natural_Finish_20261123')
WATER=Sdf.Path('/World/Water')
MARK='userProperties:lowerDistantShore20261123'
SUFFIX='lowerDistantShore20261123'
DROP=45.0  # centimeters

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('lower_shore_guard',str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing shoreline safety helper: '+str(path))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def preflight(stage,viewport=None):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('The waterfront timeline differs from expected.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter scene.')
    required=(CITY,LAND,BANK,GROUND,BUILDINGS,HILL,CONNECTOR,WATER)
    prims={p:stage.GetPrimAtPath(p) for p in required}
    if any(not p or not p.IsLoaded() for p in prims.values()): raise RuntimeError('Load the city, hill, water and existing shoreline connector first.')
    if prims[CITY].GetAttribute(MARK): raise RuntimeError('This shoreline lowering preview is already applied.')
    finish=stage.GetPrimAtPath(FINISH)
    if finish and not finish.IsLoaded(): raise RuntimeError('Load the optional finished shoreline first.')
    h=_helper();water0=h._bounds(prims[WATER],0);waterend=h._bounds(prims[WATER],1120)
    land=h._bounds(prims[LAND],0);bank=h._bounds(prims[BANK],0)
    y0=water0.GetMax()[1];yend=waterend.GetMax()[1];landy=land.GetMax()[1];banky=bank.GetMin()[1]
    if not (0 < landy-y0 < 300 and -30 <= banky-y0 <= 35 and 100 < yend-y0 < 160):
        raise RuntimeError('The shoreline or water heights differ from the expected scene; no changes made.')
    if landy-DROP<y0+30: raise RuntimeError('Lowering by this amount would put the city surface too close to the initial water.')
    worldmove=Gf.Matrix4d(1);worldmove.SetTranslate(Gf.Vec3d(0,-DROP,0))
    cache=UsdGeom.XformCache(Usd.TimeCode(0));entries=[]
    for path in (CITY,HILL,CONNECTOR)+( (FINISH,) if finish else () ):
        p=stage.GetPrimAtPath(path); xf=UsdGeom.Xformable(p); ops=tuple(xf.GetOrderedXformOps())
        if xf.GetResetXformStack() or p.GetAttribute('xformOp:transform:'+SUFFIX) or any(o.GetAttr().GetTimeSamples() for o in ops): raise RuntimeError('Unexpected or animated shoreline transform: '+str(path))
        for attr in [xf.GetXformOpOrderAttr()]+[o.GetAttr() for o in ops]:
            if any(spec.layer==stage.GetSessionLayer() and (spec.HasInfo('default') or spec.HasInfo('timeSamples')) for spec in attr.GetPropertyStack()): raise RuntimeError('A session override controls '+str(attr.GetPath()))
        parent=cache.GetLocalToWorldTransform(p.GetParent())
        if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('Shoreline parent transform is invalid: '+str(path))
        entries.append((p,ops,parent*worldmove*parent.GetInverse()))
    inspect=(CITY,LAND,BANK,GROUND,BUILDINGS,HILL,CONNECTOR)+( (FINISH,) if finish else () )
    before_world={p:cache.GetLocalToWorldTransform(stage.GetPrimAtPath(p)) for p in inspect}
    return {'stage':stage,'root':root,'before':root.ExportToString(),'entries':entries,'before_world':before_world,'helper':h,'snapshot':h._snapshot(stage),'water0':y0,'waterend':yend,'landy':landy,'banky':banky,'finish':bool(finish)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore previous scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(CITY).GetAttribute(MARK): raise RuntimeError('The shoreline changed after the check.')
    try:
        for p,old,local in plan['entries']:
            xf=UsdGeom.Xformable(p); op=xf.AddTransformOp(opSuffix=SUFFIX)
            if not op.Set(local) or not xf.SetXformOpOrder([op]+list(old)): raise RuntimeError('Cannot lower '+str(p.GetPath()))
        cache=UsdGeom.XformCache(Usd.TimeCode(0));delta=Gf.Vec3d(0,-DROP,0)
        for path,before in plan['before_world'].items():
            after=cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))
            for q in (Gf.Vec3d(0),Gf.Vec3d(100,100,100)):
                if (after.Transform(q)-before.Transform(q)-delta).GetLength()>.02: raise RuntimeError('A background component did not lower in sync: '+str(path))
        h=plan['helper']
        if abs(h._bounds(stage.GetPrimAtPath(LAND),0).GetMax()[1]-(plan['landy']-DROP))>.03: raise RuntimeError('City surface height did not match the expected position.')
        if abs(h._bounds(stage.GetPrimAtPath(BANK),0).GetMin()[1]-(plan['banky']-DROP))>.03: raise RuntimeError('City bank height did not match the expected position.')
        if h._snapshot(stage)!=plan['snapshot']: raise RuntimeError('The waterfront, water or other animation changed unexpectedly.')
        if not stage.GetPrimAtPath(CITY).CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Cannot mark the shoreline preview.')
    except Exception:
        rollback(stage,plan);raise
    print('Lowered city, grounded buildings, hill and connected shore %.0f cm together; waterfront and existing animation unchanged.'%DROP)
    print('City land is %.1f cm above the 2030 water and %.1f cm below 2100 high water; scene not saved.'%(plan['landy']-DROP-plan['water0'],plan['waterend']-(plan['landy']-DROP)))

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before previewing.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
