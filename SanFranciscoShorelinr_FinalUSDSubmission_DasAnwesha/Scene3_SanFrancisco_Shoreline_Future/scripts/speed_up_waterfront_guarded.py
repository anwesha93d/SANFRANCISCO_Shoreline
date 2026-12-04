"""Safely shorten the open waterfront presentation, retaining the 2100 hold.

The file is intended to run inside Composer with playback paused. It changes
the editable stage only and does not save. It refuses unexpected composition.
"""
from pxr import Sdf, Usd, UsdGeom

OLD_RISE = 1400.0
OLD_END = 1520.0
NEW_RISE = 1120.0
NEW_END = 1240.0
FACTOR = 0.8
DISPLAY = Sdf.Path('/SeaLevelDisplay_Installed')

def _new_time(t):
    return t * FACTOR if t <= OLD_RISE else NEW_RISE + (t - OLD_RISE)

def _root_time_paths(layer):
    paths = []
    layer.Traverse('/', lambda path: paths.append(path) if layer.ListTimeSamplesForPath(path) else None)
    return paths

def _display_samples(stage):
    prim = stage.GetPrimAtPath(DISPLAY)
    if not prim or not prim.IsLoaded():
        raise RuntimeError('The installed display is missing or unloaded.')
    out = []
    for p in Usd.PrimRange(prim):
        for a in p.GetAttributes():
            if a.GetTimeSamples() and a.GetPath() != DISPLAY.AppendProperty('xformOp:translate:displayPlacement'):
                out.append((a, [a.Get(Usd.TimeCode(t)) for t in (0,400,660,1000,1400,1460,1520)]))
    if len(out) < 50:
        raise RuntimeError('Expected display animation is missing.')
    for a, v in out:
        if v[-1] != v[-2] or v[-2] != v[-3]:
            raise RuntimeError('Display does not hold its 2100 value: '+str(a.GetPath()))
    return out

def preflight(stage):
    if not stage:
        raise RuntimeError('Open the waterfront stage first.')
    root = stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer() != root:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=OLD_END or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1520 presentation at 60 frames per second.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:
        raise RuntimeError('Unexpected stage axis or interpolation.')
    display = stage.GetPrimAtPath(DISPLAY)
    spec = root.GetPrimAtPath(DISPLAY)
    refs = list(display.GetMetadata('references').GetAppliedItems()) if display and display.GetMetadata('references') else []
    if not spec or not spec.HasInfo('references') or len(refs)!=1 or refs[0].layerOffset!=Sdf.LayerOffset():
        raise RuntimeError('Display reference timing is different from expected.')
    if 'Sea_Level_2030_2100_Display_Forward_Hold.usdc' not in refs[0].assetPath:
        raise RuntimeError('Unexpected display asset; inspect the scene first.')
    display_samples = _display_samples(stage)
    # A second independently animated referenced asset could drift if omitted.
    # Single-sample attributes are constant and do not need retiming.
    for prim in stage.Traverse():
        if prim.GetPath().HasPrefix(DISPLAY):
            continue
        for attr in prim.GetAttributes():
            if len(attr.GetTimeSamples()) > 1:
                stack = attr.GetPropertyStack()
                if not stack or stack[0].layer != root:
                    raise RuntimeError('Independent animation needs inspection: '+str(attr.GetPath()))
    entries = []
    for path in _root_time_paths(root):
        times = root.ListTimeSamplesForPath(path)
        a = stage.GetAttributeAtPath(path)
        # Inactive prims may have authored samples but are not composable.
        if a:
            stack = a.GetPropertyStack()
            if not stack or stack[0].layer != root:
                raise RuntimeError('A stronger layer controls animated property: '+str(path))
            if a.GetTimeSamples()!=times:
                raise RuntimeError('Animation has unexpected composed samples: '+str(path))
        vals = [root.QueryTimeSample(path,t) for t in times]
        if times[0] < 0 or any(v is None for v in vals):
            raise RuntimeError('Cannot read expected animation: '+str(path))
        # At the change in timing slope preserve exactly the value interpolated
        # at the old boundary, particularly for the independently moving person.
        if times[0] < OLD_RISE < times[-1] and OLD_RISE not in times:
            if not a:
                raise RuntimeError('Cannot evaluate an inactive animation at the timing boundary: '+str(path))
            value = a.Get(Usd.TimeCode(OLD_RISE))
            if value is None: raise RuntimeError('Cannot interpolate boundary: '+str(path))
            i = next(i for i,t in enumerate(times) if t > OLD_RISE)
            times = times[:i]+[OLD_RISE]+times[i:]
            vals = vals[:i]+[value]+vals[i:]
        entries.append((path,times,vals))
    if len(entries) < 150:
        raise RuntimeError('The expected waterfront animation is incomplete.')
    water = stage.GetAttributeAtPath('/World/Water.xformOp:translate')
    bridge = stage.GetAttributeAtPath('/World/Golden_Gate_Bridge_Connected.xformOp:translate')
    deck = stage.GetAttributeAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck.xformOp:translate')
    for a in (water,bridge,deck):
        if not a or a.GetTimeSamples()!=[0.,200.,400.,600.,800.,1000.,1200.,1400.,1520.]:
            raise RuntimeError('Water, bridge or deck keys differ from the expected scene.')
    base=water.Get(0)[1]; previous=base
    for t in range(1,1521):
        v=water.Get(t)[1]
        if v < previous-1e-5 or (t>=1400 and abs(v-(base+134.112))>.001):
            raise RuntimeError('Existing water level is not forward-only and held at 2100.')
        previous=v
    ref=refs[0]
    expected={str(a.GetPath()):[a.Get(Usd.TimeCode(t)) for t in (0,400,660,1000,1400,1460,1520)] for a in (water,bridge,deck)}
    return {'root':root, 'before':root.ExportToString(), 'entries':entries, 'reference':ref,
            'display':[(str(a.GetPath()),v) for a,v in display_samples], 'expected':expected}

def rollback(stage,plan):
    root=plan['root']
    if not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore original scene edits. Do not save.')

def apply(stage,plan):
    root=plan['root']
    try:
        with Sdf.ChangeBlock():
            for path,times,vals in plan['entries']:
                for t in root.ListTimeSamplesForPath(path): root.EraseTimeSample(path,t)
                for t,v in zip(times,vals): root.SetTimeSample(path,_new_time(t),v)
        ref=plan['reference']
        newref=Sdf.Reference(ref.assetPath,ref.primPath,Sdf.LayerOffset(0,FACTOR),ref.customData)
        if not stage.GetPrimAtPath(DISPLAY).GetReferences().SetReferences([newref]):
            raise RuntimeError('Could not adjust the display timing.')
        stage.SetEndTimeCode(NEW_END)
        for path,times,values in plan['entries']:
            mapped=[_new_time(t) for t in times]
            if root.ListTimeSamplesForPath(path)!=mapped:
                raise RuntimeError('Retimed keys did not compose: '+str(path))
            if any(root.QueryTimeSample(path,t)!=v for t,v in zip(mapped,values)):
                raise RuntimeError('Retimed values changed: '+str(path))
        frames=(0,320,528,800,1120,1180,1240)
        for path,values in plan['expected'].items():
            a=stage.GetAttributeAtPath(path)
            if any(a.Get(Usd.TimeCode(t))!=v for t,v in zip(frames,values)):
                raise RuntimeError('Waterfront motion verification failed: '+path)
        for path,values in plan['display']:
            a=stage.GetAttributeAtPath(path)
            if not a or any(a.Get(Usd.TimeCode(t))!=v for t,v in zip(frames,values)):
                raise RuntimeError('Display synchronization failed: '+path)
        w=stage.GetAttributeAtPath('/World/Water.xformOp:translate'); previous=w.Get(0)[1]
        for t in range(1,1241):
            v=w.Get(t)[1]
            if v < previous-1e-5 or (t>=1120 and abs(v-(w.Get(0)[1]+134.112))>.001):
                raise RuntimeError('Retimed water level failed its forward/hold check.')
            previous=v
    except Exception:
        rollback(stage,plan)
        raise
    print('Rise retimed to frames 0–1120; 2100 holds through frame 1240 (2 seconds).')
    print('Water, platform, bridge, display and authored motions remain synchronized. Scene not saved.')

def run_in_composer():
    import omni.usd
    import omni.timeline
    timeline=omni.timeline.get_timeline_interface()
    if timeline.is_playing(): raise RuntimeError('Pause playback before applying the timing update.')
    stage=omni.usd.get_context().get_stage()
    plan=preflight(stage)
    current=timeline.get_current_time(); looping=timeline.is_looping(); zoomed=timeline.is_zoomed()
    zoom_start=timeline.get_zoom_start_time(); zoom_end=timeline.get_zoom_end_time()
    try:
        apply(stage,plan)
        timeline.set_end_time(NEW_END/60)
        timeline.set_looping(False)
        timeline.set_zoom_range(0,NEW_END/60)
        timeline.set_current_time(0)
    except Exception:
        rollback(stage,plan)
        timeline.set_end_time(OLD_END/60)
        timeline.set_looping(looping)
        if zoomed: timeline.set_zoom_range(zoom_start,zoom_end)
        else: timeline.clear_zoom()
        timeline.set_current_time(current)
        raise

if __name__=='__main__': run_in_composer()
