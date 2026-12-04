"""Replace the humanoid's flight with a surface-level sample mission.

Run once in the open future scene after the amber sample-handoff update,
with playback paused. The mission is authored visual storytelling, not
fluid physics or real sample data. No scene file is saved by this script.
"""
import math
from pxr import Gf, Usd, UsdGeom, Vt

MARK = '/Future_Robot_Water_Sample_Mission_20261129'
OLD = '/Future_Amber_Drone_Sample_Handoff_20261128'
STATION = '/Future_Humanoid_Research_Station_20261128'
RIG = STATION + '/Robot'
BODY = RIG + '/Asset/Waterfront_Research_Robot_V2'
WRIST = BODY + '/Right_wrist_actuator'
CRAFT = '/Future_Visible_Manta_Research_Robot_20261128/Craft'
LAB = '/Separate_Scientist_Podium_20261126/Deck/Platform'
WATER = '/World/Water'

def need(stage, path):
    prim = stage.GetPrimAtPath(path)
    if not prim:
        raise RuntimeError('Required scene element is missing: ' + path)
    return prim

def smooth(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)

def invisible(prim):
    attr = UsdGeom.Imageable(prim).GetVisibilityAttr()
    attr.Set(UsdGeom.Tokens.invisible)
    for time in attr.GetTimeSamples():
        attr.Set(UsdGeom.Tokens.invisible, Usd.TimeCode(time))

def apply(stage):
    if not stage:
        raise RuntimeError('Open the future waterfront scene first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):
        raise RuntimeError('The water sample mission is already present.')
    if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
        raise RuntimeError('Expected the Y-up centimeter future scene.')
    station, rig, body, wrist, craft, water, lab, vial = [need(stage, p) for p in
        (STATION, RIG, BODY, WRIST, CRAFT, WATER, LAB, OLD + '/SampleVial')]
    cable = need(stage, OLD + '/RetrievalCable')
    move = rig.GetAttribute('xformOp:translate')
    wa = water.GetAttribute('xformOp:translate')
    water_times = wa.GetTimeSamples() if wa else []
    if not move or not move.GetTimeSamples() or len(water_times) < 2:
        raise RuntimeError('The existing robot or water animation is missing.')
    start, end = float(stage.GetStartTimeCode()), float(stage.GetEndTimeCode())
    if end <= start or stage.GetInterpolationType() != Usd.InterpolationTypeLinear:
        raise RuntimeError('Expected a nonempty linear timeline.')
    times = sorted(set([start, end] + move.GetTimeSamples() + water_times +
        [start + i * 5 for i in range(int((end-start)//5)+1)] +
        [start + (end-start)*p for p in (.10,.36,.42,.44,.50,.52,.57,.62,.90)]))
    cache = UsdGeom.BBoxCache(Usd.TimeCode(start), ['default','render','proxy'])
    wb = cache.ComputeWorldBound(water).ComputeAlignedRange()
    lb = cache.ComputeWorldBound(lab).ComputeAlignedRange()
    if wb.IsEmpty() or lb.IsEmpty():
        raise RuntimeError('Cannot measure the water or lab platform.')
    surface0, water0 = float(wb.GetMax()[1]), float(wa.Get(start)[1])
    water_values = [wa.Get(t) for t in water_times]
    craft_move = craft.GetAttribute('xformOp:translate')
    if not craft_move or not craft_move.GetTimeSamples():
        raise RuntimeError('The surface drone animation is missing.')
    drone_parent = UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(craft.GetParent())
    for axis in (Gf.Vec3d(1,0,0), Gf.Vec3d(0,0,1)):
        if (drone_parent.TransformDir(axis)-axis).GetLength() > 1e-5:
            raise RuntimeError('The surface drone parent has an unexpected orientation.')
    craft_original = {t: craft_move.Get(Usd.TimeCode(t)) for t in times}
    # Approach from the lab side of the craft, clear of its wings. The lab
    # endpoint remains outside its supports at water level.
    base = Gf.Vec3d(lb.GetMax()[0] + 170.0, 0, lb.GetMidpoint()[2] + 75.0)
    before = layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage, MARK)
        # Remove the whole former work float and its console, retaining the
        # robot and material scope. Existing research lab is a separate prim.
        for child in station.GetChildren():
            if child.GetName() not in ('Robot', 'Looks'):
                invisible(child)
        for path in (BODY + '/Mission_Thrusters_20261128',
                     '/Future_Robot_Flight_And_Lights_20261128/WaterScan',
                     '/Future_Robot_Flight_And_Lights_20261128/Hand_Probe',
                     CRAFT + '/ScanPulse', OLD + '/RetrievalCable'):
            prim = stage.GetPrimAtPath(path)
            if prim:
                invisible(prim)
        # Bring the surface drone's patrol into the full-view shot and closer
        # to the lab, preserving its existing height and motion pattern.
        for t in times:
            v = craft_original[t]
            craft_move.Set(type(v)(v[0]-400, v[1], v[2]+700), Usd.TimeCode(t))
        # Restore the neutral legs from the prior flight pose, avoiding bent
        # flying legs while the robot glides with lower legs in the water.
        for part in body.GetChildren():
            attr = part.GetAttribute('xformOp:transform:flightPose')
            if attr and attr.GetTimeSamples():
                samples = attr.GetTimeSamples()
                neutral = attr.Get(Usd.TimeCode(samples[0]))
                for t in samples:
                    attr.Set(neutral, Usd.TimeCode(t))
        plans = []
        for t in times:
            c = UsdGeom.XformCache(Usd.TimeCode(t))
            sm = c.GetLocalToWorldTransform(station)
            for axis in (Gf.Vec3d(1,0,0), Gf.Vec3d(0,1,0), Gf.Vec3d(0,0,1)):
                if (sm.TransformDir(axis)-axis).GetLength() > 1e-5:
                    raise RuntimeError('Robot station orientation differs from the expected scene.')
            old = Gf.Vec3d(move.Get(Usd.TimeCode(t)))
            wrist_world = c.GetLocalToWorldTransform(wrist).ExtractTranslation()
            wrist_offset = wrist_world - sm.ExtractTranslation() - old
            target = c.GetLocalToWorldTransform(craft).Transform(Gf.Vec3d(-175, 30, 0))
            plans.append((t, sm.ExtractTranslation(), wrist_offset, target))
        for t, station_pos, wrist_offset, target in plans:
            p = (t-start)/(end-start)
            travel = smooth((p-.10)/.26) * (1-smooth((p-.62)/.28))
            # Arc the return slightly away from the separate flying drone.
            return_arc = 360*travel*(1-travel) if p > .62 else 0.
            surface = surface0 + float(wa.Get(Usd.TimeCode(t))[1]) - water0
            # Feet remain below the mean surface; the rest of the robot is
            # visible. A very slight bob reads as movement through water.
            desired = Gf.Vec3d(base[0] + travel*(target[0]-wrist_offset[0]-base[0]) + return_arc,
                surface - 29 + 1.5*math.sin(p*math.pi*8)*travel,
                base[2] + travel*(target[2]-wrist_offset[2]-base[2]))
            local = desired - station_pos
            move.Set(type(move.Get(t))(*local), Usd.TimeCode(t))
        # Move the existing sample vial from the water craft to the robot's
        # hand, with a short retracting sampling line during the transfer.
        vial_pos = vial.GetAttribute('xformOp:translate')
        vial_vis = UsdGeom.Imageable(vial).GetVisibilityAttr()
        fill = need(stage, OLD + '/SampleVial/Water')
        fill_scale = fill.GetAttribute('xformOp:scale')
        fill_move = fill.GetAttribute('xformOp:translate')
        line_points = UsdGeom.BasisCurves(cable).GetPointsAttr()
        line_visibility = UsdGeom.Imageable(cable).GetVisibilityAttr()
        for t in times:
            p = (t-start)/(end-start)
            c = UsdGeom.XformCache(Usd.TimeCode(t))
            port = c.GetLocalToWorldTransform(craft).Transform(Gf.Vec3d(-105, 35, 0))
            hand = c.GetLocalToWorldTransform(wrist).ExtractTranslation() + Gf.Vec3d(0,-14,0)
            transfer = smooth((p-.52)/.05)
            position = port * (1-transfer) + hand * transfer
            vial_pos.Set(position, Usd.TimeCode(t))
            vial_vis.Set('inherited' if p >= .44 else 'invisible', Usd.TimeCode(t))
            wrist_pos = hand + Gf.Vec3d(0,14,0)
            line_points.Set(Vt.Vec3fArray([Gf.Vec3f(*wrist_pos), Gf.Vec3f(position[0],position[1]+16,position[2])]), Usd.TimeCode(t))
            line_visibility.Set('inherited' if .44 <= p < .57 else 'invisible', Usd.TimeCode(t))
            amount = smooth((p-.44)/.06)
            fill_scale.Set(Gf.Vec3f(1,max(.001,amount),1), Usd.TimeCode(t))
            fill_move.Set(Gf.Vec3d(0,-7+7*amount,0), Usd.TimeCode(t))
        if wa.GetTimeSamples() != water_times or [wa.Get(t) for t in water_times] != water_values:
            raise RuntimeError('The existing water animation changed unexpectedly.')
        stage.GetPrimAtPath(MARK).SetCustomDataByKey('description',
            'Illustrative water-level robot sample trip; not fluid simulation or real sampling.')
        print('Water-level robot mission is ready. The scene has not been saved.')
    except Exception:
        if not layer.ImportFromString(before):
            raise RuntimeError('Could not restore the root layer; do not save the scene.')
        raise

if __name__ == '__main__':
    import omni.usd, omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before running the script.')
    apply(omni.usd.get_context().get_stage())
