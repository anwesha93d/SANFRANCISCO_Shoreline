"""Enlarge the display, separate YEAR from its digits and pulse a red warning.

Edits the open stage only; does not save it. The colour is an illustrative
warning treatment and does not represent a measured alert threshold.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

DISPLAY = Sdf.Path('/SeaLevelDisplay_Installed')
SIGNAL = DISPLAY.AppendPath('RiseProgressSignal/SignalMaterial/Surface')
LABEL = DISPLAY.AppendPath('Labels/YearLabel')
SCENARIO = DISPLAY.AppendPath('Labels/Scenario')
MARK = 'userProperties:displayWarningGap20261123'
FRAMES = (0, 310, 620, 930, 1120, 1240)
FLASH = (SIGNAL.AppendProperty('inputs:diffuseColor'), SIGNAL.AppendProperty('inputs:emissiveColor'))

def _snapshot(stage):
    result=[]
    for p in Usd.PrimRange(stage.GetPrimAtPath(DISPLAY)):
        for a in p.GetAttributes():
            if a.GetPath() in FLASH: continue
            t=tuple(a.GetTimeSamples())
            if t: result.append((str(a.GetPath()),t,tuple(a.Get(Usd.TimeCode(v)) for v in t)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),result)

def _relative(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Missing display component: '+str(path))
    b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeRelativeBound(p,stage.GetPrimAtPath(DISPLAY)).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure display component: '+str(path))
    return b

def _corners(box):
    a,b=box.GetMin(),box.GetMax()
    return [Gf.Vec3d(x,y,z) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]

def _rect(view,projection,points):
    out=[]
    for p in points:
        q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
        if q[3]<=1e-6: raise RuntimeError('Display is behind the current camera.')
        out.append((q[0]/q[3],q[1]/q[3]))
    return (min(p[0] for p in out),max(p[0] for p in out),min(p[1] for p in out),max(p[1] for p in out))

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the scene and its waterfront camera first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Unexpected waterfront timeline.')
    d=stage.GetPrimAtPath(DISPLAY); label=stage.GetPrimAtPath(LABEL); shader=UsdShade.Shader(stage.GetPrimAtPath(SIGNAL))
    if not d or not d.IsLoaded() or not label or not shader: raise RuntimeError('Display, year label or existing warning border is missing.')
    if d.GetAttribute(MARK): raise RuntimeError('This display update is already applied.')
    ops=UsdGeom.Xformable(d).GetOrderedXformOps()
    scale=[o.GetAttr() for o in ops if str(o.GetOpName())=='xformOp:scale:displaySize']
    if len(scale)!=1 or scale[0].GetTimeSamples() or scale[0].Get() is None: raise RuntimeError('Unexpected display scale.')
    labelops=UsdGeom.Xformable(label).GetOrderedXformOps()
    move=[o.GetAttr() for o in labelops if str(o.GetOpName())=='xformOp:translate']
    if len(move)!=1 or move[0].GetTimeSamples() or move[0].Get() is None: raise RuntimeError('Unexpected year label position.')
    for a in (scale[0],move[0]):
        if any(spec.layer==stage.GetSessionLayer() and spec.HasInfo('default') for spec in a.GetPropertyStack()): raise RuntimeError('A session override controls '+str(a.GetPath()))
    year=[DISPLAY.AppendChild('Year_%d_%s'%(i,letter)) for i in range(4) for letter in 'abcdefg']
    top=max(_relative(stage,p).GetMax()[1] for p in year)
    lab=_relative(stage,LABEL); scenario=_relative(stage,SCENARIO)
    oldgap=lab.GetMin()[1]-top
    shift=max(0.,5.-oldgap)
    divider=_relative(stage,DISPLAY.AppendChild('DataDivider'))
    if lab.GetMax()[1]+shift > min(scenario.GetMin()[1]-5.,divider.GetMin()[1]-1.): raise RuntimeError('Not enough room to separate YEAR from the number without overlapping the heading or divider.')
    view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12 or abs(projection.GetDeterminant())<1e-12: raise RuntimeError('Current camera view is invalid.')
    contexts=[]
    body=stage.GetPrimAtPath(DISPLAY.AppendChild('Body'))
    if not body: raise RuntimeError('Display screen is missing.')
    for t in FRAMES:
        cache=UsdGeom.XformCache(Usd.TimeCode(t));world=cache.GetLocalToWorldTransform(d)
        bbox=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(body).ComputeAlignedRange()
        if bbox.IsEmpty() or abs(world.GetDeterminant())<1e-12: raise RuntimeError('Display screen cannot be measured.')
        local=[world.GetInverse().Transform(p) for p in _corners(bbox)]
        contexts.append((world,local))
    factor=None
    for f in (1.12,1.10,1.08,1.06):
        rects=[_rect(view,projection,[world.Transform(Gf.Vec3d(p[0]*f,p[1]*f,p[2])) for p in local]) for world,local in contexts]
        if all(r[0]>=-.99 and r[1]<=.99 and r[2]>=-.99 and r[3]<=.99 for r in rects): factor=f;break
    if factor is None: raise RuntimeError('The display cannot be enlarged without cropping in this view. Use a wider camera view first.')
    inputs=[]
    for name in ('diffuseColor','emissiveColor'):
        inp=shader.GetInput(name)
        if not inp or inp.GetAttr().GetTypeName()!=Sdf.ValueTypeNames.Color3f: raise RuntimeError('Warning border has an unexpected material.')
        inputs.append(inp.GetAttr())
    return {'stage':stage,'root':root,'before':root.ExportToString(),'display':d,'scale':scale[0],'oldscale':scale[0].Get(),'label':move[0],'oldlabel':move[0].Get(),'shift':shift,'oldgap':oldgap,'factor':factor,'inputs':inputs,'snapshot':_snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or plan['display'].GetAttribute(MARK): raise RuntimeError('Display changed after preflight.')
    try:
        a=plan['oldscale'];f=plan['factor']
        if not plan['scale'].Set(type(a)(a[0]*f,a[1]*f,a[2])): raise RuntimeError('Could not enlarge display.')
        b=plan['oldlabel']
        if not plan['label'].Set(type(b)(b[0],b[1]+plan['shift'],b[2])): raise RuntimeError('Could not separate year label.')
        for attr in plan['inputs']:
            for t in attr.GetTimeSamples():
                if not attr.ClearAtTime(Usd.TimeCode(t)): raise RuntimeError('Could not replace the warning colour animation.')
        diffuse,emission=plan['inputs']
        if not diffuse.Set(Gf.Vec3f(.95,.035,.025)) or not emission.Set(Gf.Vec3f(.85,.018,.01)): raise RuntimeError('Could not set initial red warning.')
        # A gentle pulse every 124 frames, exactly closing at timeline end.
        for t in range(0,1241,62):
            bright=(t//62)%2==0
            if not diffuse.Set(Gf.Vec3f(.95,.035,.025) if bright else Gf.Vec3f(.28,.012,.008),Usd.TimeCode(t)): raise RuntimeError('Could not animate warning.')
            if not emission.Set(Gf.Vec3f(.85,.018,.01) if bright else Gf.Vec3f(.15,.005,.003),Usd.TimeCode(t)): raise RuntimeError('Could not animate warning glow.')
        if not plan['display'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Could not mark display update.')
        if _snapshot(stage)!=plan['snapshot']: raise RuntimeError('Display values or timing changed unexpectedly.')
        if _relative(stage,LABEL).GetMin()[1]-max(_relative(stage,DISPLAY.AppendChild('Year_%d_%s'%(i,c))).GetMax()[1] for i in range(4) for c in 'abcdefg') < 4.99: raise RuntimeError('Year label gap did not meet its target.')
    except Exception:
        rollback(stage,plan);raise
    print('Display enlarged by %.0f%%; YEAR label separated; red border pulses from frame 0.'%((plan['factor']-1)*100))
    print('Display values and timeline unchanged. The red colour is an illustrative warning, not an alert threshold.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before previewing.')
    s=omni.usd.get_context().get_stage();v=get_active_viewport();apply(s,preflight(s,v))
