"""Slow and extend the existing Future shoreline fog. Leaves the stage unsaved."""
from pathlib import Path
from pxr import Gf, Sdf, UsdGeom

ROOT = Sdf.Path('/Shoreline_Flow_Fog_20261126')
MARK = 'futureFogWiderSlower20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_waterfront_partial_working_20261126.usd':
        raise RuntimeError('Open the Future working scene first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    fog = stage.GetPrimAtPath(ROOT)
    sim = stage.GetPrimAtPath(ROOT.AppendChild('flowSimulate'))
    if not fog or not sim or sim.GetTypeName() != 'FlowSimulate' or UsdGeom.Imageable(fog).ComputeVisibility() == 'invisible':
        raise RuntimeError('The visible Future shoreline fog was not found.')
    if sim.GetCustomDataByKey(MARK):
        print('The wider, slower Future fog adjustment is already applied.')
        return
    speed = sim.GetAttribute('timeScale')
    if not speed or speed.GetTimeSamples() or speed.GetConnections() or speed.Get() is None:
        raise RuntimeError('The fog speed control is unavailable or animated.')
    old_speed = speed.Get()
    if not .3 <= old_speed <= 2:
        raise RuntimeError('The existing fog speed is outside the expected range.')
    banks = [p for p in fog.GetChildren() if p.GetTypeName() == 'FlowEmitterSphere' and p.GetName().startswith('Bank_')]
    if len(banks) < 5 or any(not p.GetAttribute('enabled').Get() for p in banks):
        raise RuntimeError('The expected active fog bank is incomplete.')
    for p in banks:
        for name in ('position', 'radius', 'layer'):
            a = p.GetAttribute(name)
            if not a or a.Get() is None or a.GetTimeSamples() or a.GetConnections():
                raise RuntimeError('The existing fog bank has unexpected controls.')
    banks.sort(key=lambda p: p.GetAttribute('position').Get()[2])
    left, right = banks[0], banks[-1]
    a = left.GetAttribute('position').Get(); b = right.GetAttribute('position').Get()
    step = (b[2]-a[2])/(len(banks)-1)
    if not 300 < step < 1700 or any(p.GetAttribute('layer').Get() != left.GetAttribute('layer').Get() for p in banks):
        raise RuntimeError('The fog spacing or layer differs from the expected shoreline bank.')
    destinations = [(left, ROOT.AppendChild('WiderShoreLeft_20261130'), Gf.Vec3f(a[0],a[1],a[2]-step)),
                    (right, ROOT.AppendChild('WiderShoreRight_20261130'), Gf.Vec3f(b[0],b[1],b[2]+step))]
    for source, target, _ in destinations:
        if stage.GetPrimAtPath(target) or not layer.GetPrimAtPath(source.GetPath()):
            raise RuntimeError('Cannot safely add the requested fog coverage.')
    created = []
    try:
        for source, target, position in destinations:
            if not Sdf.CopySpec(layer, source.GetPath(), layer, target):
                raise RuntimeError('Could not extend the shoreline fog.')
            created.append(target)
            p = stage.GetPrimAtPath(target)
            if not p or not p.GetAttribute('position').Set(position):
                raise RuntimeError('Could not place the extended fog.')
        if not speed.Set(float(old_speed) * .45):
            raise RuntimeError('Could not slow the shoreline fog.')
        sim.SetCustomDataByKey(MARK, .45)
        if len(created) != 2 or abs(speed.Get()-old_speed*.45) > .0001:
            raise RuntimeError('Fog adjustment verification failed.')
        print('Future fog simulation slowed to 45% of prior speed; extended one emitter spacing at each end.')
        print('Stage not saved. Live fog can require warm-up after a cold start.')
    except Exception:
        speed.Set(old_speed)
        sim.ClearCustomDataByKey(MARK)
        for target in created:
            stage.RemovePrim(target)
        raise

if __name__ == '__main__':
    import omni.usd, omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
