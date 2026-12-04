"""Further slow the Present sailboat and keep its wake in sync.

Run once in the open Present stage with playback paused. Does not save.
"""
from pathlib import Path
from pxr import Gf, Usd, UsdGeom, Vt

BOAT = '/World/Present_Shore_Life_2026/Sailboat'
WAKE = '/World/Present_Shore_Life_2026/Moderate_Sailboat_Wake_20261130'
MARK = 'presentBoatGentlerSpeed20261130'
FACTOR = 0.8

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_present.usd':
        raise RuntimeError('Open the Present scene first.')
    if stage.GetEditTarget().GetLayer() != stage.GetRootLayer() or not stage.GetRootLayer().permissionToEdit:
        raise RuntimeError('Select the editable Present root layer first.')
    boat = stage.GetPrimAtPath(BOAT)
    wake = stage.GetPrimAtPath(WAKE)
    if not boat or not wake or not boat.GetCustomDataByKey('presentBoatModerateSpeed20261130'):
        raise RuntimeError('The expected previous boat and wake adjustment is missing.')
    if boat.GetCustomDataByKey(MARK):
        print('The gentler boat speed is already applied.')
        return
    move, yaw = boat.GetAttribute('xformOp:translate'), boat.GetAttribute('xformOp:rotateY')
    if not move or not yaw or move.GetConnections() or yaw.GetConnections():
        raise RuntimeError('The boat animation controls are unavailable.')
    times = move.GetTimeSamples()
    if len(times) < 20 or times != yaw.GetTimeSamples() or times[0] != 0 or times[-1] < 660:
        raise RuntimeError('The boat animation differs from the expected course.')
    # Read all old values before authoring any new samples.
    snapshots = []
    for attr in (move, yaw):
        snapshots.append((attr, attr.Get(), [(t, attr.Get(Usd.TimeCode(t))) for t in times]))
    motion = []
    for t in times:
        at_t = move.Get(Usd.TimeCode(t))
        slower = move.Get(Usd.TimeCode(t * FACTOR))
        heading = yaw.Get(Usd.TimeCode(t * FACTOR))
        if at_t is None or slower is None or heading is None:
            raise RuntimeError('The boat animation is incomplete.')
        motion.append((t, type(at_t)(slower[0], at_t[1], slower[2]), heading))
    wake_data = []
    for i in range(7):
        mesh = UsdGeom.Mesh.Get(stage, WAKE + '/Ripple_%02d' % i)
        if not mesh:
            raise RuntimeError('The expected wake is incomplete.')
        attr = mesh.GetPointsAttr()
        wt = attr.GetTimeSamples()
        if len(wt) < 2 or wt[0] != 0:
            raise RuntimeError('The wake animation is incomplete.')
        original = [(t, attr.Get(Usd.TimeCode(t))) for t in wt]
        snapshots.append((attr, attr.Get(), original))
        new = []
        for t, current in original:
            slower = attr.Get(Usd.TimeCode(t * FACTOR))
            if current is None or slower is None or len(current) != len(slower):
                raise RuntimeError('The wake points are incomplete.')
            new.append((t, Vt.Vec3fArray([Gf.Vec3f(s[0], c[1], s[2]) for c, s in zip(current, slower)])))
        wake_data.append((attr, new))
    try:
        for t, position, heading in motion:
            move.Set(position, Usd.TimeCode(t))
            yaw.Set(heading, Usd.TimeCode(t))
        move.Set(motion[0][1]); yaw.Set(motion[0][2])
        for attr, values in wake_data:
            for t, value in values:
                attr.Set(value, Usd.TimeCode(t))
            attr.Set(values[0][1])
        boat.SetCustomDataByKey(MARK, FACTOR)
        print('Boat travel and wake are now 20% slower than before; water-height motion is preserved. Scene not saved.')
    except Exception:
        for attr, default, values in snapshots:
            for t, value in values:
                attr.Set(value, Usd.TimeCode(t))
            if default is not None:
                attr.Set(default)
        boat.ClearCustomDataByKey(MARK)
        raise

if __name__ == '__main__':
    import omni.usd, omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
