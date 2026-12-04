"""Reduce both future-scene drones and the drone alert to 70% of their size.

Run with playback paused. Their paths, alert timing, indicator animation,
water and projection data are preserved. This script does not save the stage.
"""
from pxr import Gf,Usd,UsdGeom

FACTOR=.70
DRONES=('/Future_Aerial_And_Manta_20261128/Survey_Drone',
        '/Future_Visible_Manta_Research_Robot_20261128/Craft')
SCREEN='/Future_Lightweight_Alert_Playback_Idle_Repair_20261129/ScreenRig'
WATER='/World/Water'
MARK='/Future_Reduced_Drone_And_Alert_Size_20261129'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene element is missing: '+path)
    return p

def apply(stage):
    if not stage:raise RuntimeError('Open the future waterfront scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):
        print('Both drones and the alert were already resized. No changes made.');return
    drones=[need(stage,p) for p in DRONES];screen=need(stage,SCREEN);water=need(stage,WATER)
    for drone in drones:
        if drone.GetAttribute('xformOp:scale:droneSize20261129'):
            raise RuntimeError('A drone-size operation already exists without the expected marker.')
    matrix=screen.GetAttribute('xformOp:transform')
    if not matrix or not matrix.GetTimeSamples():raise RuntimeError('The animated drone alert screen was not found.')
    keys=set(matrix.GetTimeSamples());drone_original=[]
    for drone in drones:
        for op in UsdGeom.Xformable(drone).GetOrderedXformOps():
            a=op.GetAttr();times=a.GetTimeSamples();values=[a.Get(t) for t in times]
            drone_original.append((a,times,values))
            if drone==drones[0]:keys.update(times)
    keys=sorted(keys);screen_visibility=UsdGeom.Imageable(screen).GetVisibilityAttr();vis_keys=screen_visibility.GetTimeSamples();vis_values=[screen_visibility.Get(t) for t in vis_keys]
    wa=water.GetAttribute('xformOp:translate');water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys]
    # Screen transforms live under a separate parent; record the screen's and
    # drone's world positions before editing so the smaller screen stays near it.
    records=[]
    for t in keys:
        m=matrix.Get(Usd.TimeCode(t))
        if m is None:raise RuntimeError('Missing alert screen transform at frame '+str(t))
        cache=UsdGeom.XformCache(Usd.TimeCode(t));drone_world=cache.GetLocalToWorldTransform(drones[0]).ExtractTranslation()
        parent_world=cache.GetLocalToWorldTransform(screen.GetParent());origin=parent_world.Transform(Gf.Vec3d(m[3][0],m[3][1],m[3][2]))
        desired=drone_world+(origin-drone_world)*FACTOR;local=parent_world.GetInverse().Transform(desired)
        records.append((t,Gf.Matrix4d(m),local))
    check_times=sorted(set([keys[0],keys[len(keys)//2],keys[-1]]))
    positions=[[UsdGeom.XformCache(t).GetLocalToWorldTransform(p).ExtractTranslation() for t in check_times] for p in drones]
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        for drone in drones:
            UsdGeom.Xformable(drone).AddScaleOp(opSuffix='droneSize20261129').Set(Gf.Vec3f(FACTOR,FACTOR,FACTOR))
        for t,old,origin in records:
            m=Gf.Matrix4d(old)
            for i in range(3):
                for j in range(3):m[i,j]=old[i,j]*FACTOR
            for j in range(3):m[3,j]=origin[j]
            matrix.Set(m,Usd.TimeCode(t))
        for p,old_positions in zip(drones,positions):
            now=[UsdGeom.XformCache(t).GetLocalToWorldTransform(p).ExtractTranslation() for t in check_times]
            if any((a-b).GetLength()>1e-5 for a,b in zip(old_positions,now)):raise RuntimeError('Drone flight path unexpectedly moved.')
        for a,times,values in drone_original:
            if a.GetTimeSamples()!=times or [a.Get(t) for t in times]!=values:raise RuntimeError('Drone animation unexpectedly changed.')
        if screen_visibility.GetTimeSamples()!=vis_keys or [screen_visibility.Get(t) for t in vis_keys]!=vis_values:raise RuntimeError('Alert timing unexpectedly changed.')
        if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values:raise RuntimeError('Water data unexpectedly changed.')
        print('Both drones and the alert screen are 70 percent of their previous size. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
