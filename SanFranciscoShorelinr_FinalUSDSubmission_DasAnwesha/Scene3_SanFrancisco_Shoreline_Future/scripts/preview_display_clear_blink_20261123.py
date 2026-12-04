"""Make the existing display warning visibly blink and enlarge it slightly.

Works on the open USD stage only. This visual effect is illustrative and does
not encode any measured flood alert. It never saves the scene.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

DISPLAY = Sdf.Path('/SeaLevelDisplay_Installed')
SIGNAL = DISPLAY.AppendChild('RiseProgressSignal')
SHADER = SIGNAL.AppendPath('SignalMaterial/Surface')
MARK = 'userProperties:clearWarningBlink20261123'
ANIMATED = {SHADER.AppendProperty('inputs:'+n) for n in ('diffuseColor','emissiveColor','opacity')}

def _snapshot(stage):
    samples = []
    for p in Usd.PrimRange(stage.GetPrimAtPath(DISPLAY)):
        for a in p.GetAttributes():
            if a.GetPath() in ANIMATED: continue
            times = tuple(a.GetTimeSamples())
            if times: samples.append((str(a.GetPath()), times, tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(), stage.GetEndTimeCode(), stage.GetTimeCodesPerSecond(), samples)

def preflight(stage, viewport=None):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Unexpected waterfront timeline.')
    display=stage.GetPrimAtPath(DISPLAY)
    shader=UsdShade.Shader(stage.GetPrimAtPath(SHADER))
    if not display or not display.IsLoaded() or not shader: raise RuntimeError('The display or its warning border is missing.')
    if display.GetAttribute(MARK): raise RuntimeError('This clearer warning preview is already applied.')
    ops=UsdGeom.Xformable(display).GetOrderedXformOps()
    scales=[o.GetAttr() for o in ops if str(o.GetOpName())=='xformOp:scale:displaySize']
    if len(scales)!=1 or scales[0].GetTimeSamples() or scales[0].Get() is None: raise RuntimeError('Unexpected display scale.')
    bars=[]
    for name in ('Upper','Left','Right'):
        prim=stage.GetPrimAtPath(SIGNAL.AppendChild(name))
        if not prim: raise RuntimeError('Missing warning border: '+name)
        found=[o.GetAttr() for o in UsdGeom.Xformable(prim).GetOrderedXformOps() if o.GetOpType()==UsdGeom.XformOp.TypeScale]
        if len(found)!=1 or found[0].GetTimeSamples() or found[0].Get() is None: raise RuntimeError('Unexpected warning border shape: '+name)
        old=found[0].Get()
        if any(float(v)<=0 for v in old): raise RuntimeError('Invalid warning border size: '+name)
        bars.append((name,found[0],old))
    for attr in [scales[0]]+[a for _,a,_ in bars]:
        if any(spec.layer==stage.GetSessionLayer() and spec.HasInfo('default') for spec in attr.GetPropertyStack()): raise RuntimeError('A session override controls '+str(attr.GetPath()))
    diffuse=shader.GetInput('diffuseColor'); emissive=shader.GetInput('emissiveColor')
    if not diffuse or not emissive: raise RuntimeError('The warning material is not available.')
    for inp in (diffuse,emissive,shader.GetInput('opacity')):
        if inp and any(spec.layer==stage.GetSessionLayer() and (spec.HasInfo('default') or spec.HasInfo('timeSamples')) for spec in inp.GetAttr().GetPropertyStack()):
            raise RuntimeError('A session override controls the warning material.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'display':display,'scale':scales[0],
            'oldscale':scales[0].Get(),'bars':bars,'shader':shader,'snapshot':_snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore previous scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or plan['display'].GetAttribute(MARK): raise RuntimeError('The display changed after preflight.')
    try:
        s=plan['oldscale']
        if not plan['scale'].Set(type(s)(s[0]*1.06,s[1]*1.06,s[2])): raise RuntimeError('Cannot enlarge display.')
        for name,attr,old in plan['bars']:
            new=type(old)(old[0],old[1]*1.75,old[2]) if name=='Upper' else type(old)(old[0]*1.75,old[1],old[2])
            if not attr.Set(new): raise RuntimeError('Cannot thicken warning border.')
        shader=plan['shader']
        inputs=[shader.GetInput('diffuseColor'),shader.GetInput('emissiveColor'),shader.GetInput('opacity')]
        if not inputs[2]: inputs[2]=shader.CreateInput('opacity',Sdf.ValueTypeNames.Float)
        for inp in inputs:
            a=inp.GetAttr()
            for t in a.GetTimeSamples():
                if not a.ClearAtTime(Usd.TimeCode(t)): raise RuntimeError('Cannot replace old warning animation.')
        diffuse,emission,opacity=[p.GetAttr() for p in inputs]
        diffuse.Set(Gf.Vec3f(1.,.025,.015));emission.Set(Gf.Vec3f(1.,.01,.005));opacity.Set(1.)
        # Hold bright and dim phases with quick transitions; exactly closes at
        # frame 1240 for a replayable 124-frame cycle at 60 fps.
        for base in range(0,1240,124):
            for offset,alpha in ((0,1.),(26,1.),(31,.06),(88,.06),(93,1.)):
                t=Usd.TimeCode(base+offset)
                if not opacity.Set(alpha,t): raise RuntimeError('Cannot animate warning opacity.')
                if not diffuse.Set(Gf.Vec3f(1.,.025,.015),t): raise RuntimeError('Cannot set warning color.')
                if not emission.Set(Gf.Vec3f(1.,.01,.005) if alpha==1. else Gf.Vec3f(.03,0.,0.),t): raise RuntimeError('Cannot animate warning glow.')
        for attr,val in ((opacity,1.),(diffuse,Gf.Vec3f(1.,.025,.015)),(emission,Gf.Vec3f(1.,.01,.005))):
            if not attr.Set(val,Usd.TimeCode(1240)): raise RuntimeError('Cannot close the warning loop.')
        if not plan['display'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Cannot mark the warning preview.')
        if _snapshot(stage)!=plan['snapshot']: raise RuntimeError('Display values or timeline changed unexpectedly.')
    except Exception:
        rollback(stage,plan);raise
    print('Display enlarged 6%; warning border thickened and blinks with opacity from frame 0. Other display animation unchanged.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage(),preflight(omni.usd.get_context().get_stage()))
