"""Widen the meter and color its rise-indicator stripe as water rises.

The stripe is illustrative progress, not a flood-warning threshold. It is
keyed to the same measured relative rise as the existing water animation.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

DISPLAY=Sdf.Path('/SeaLevelDisplay_Installed')
WATER=Sdf.Path('/World/Water')
SIGNAL=DISPLAY.AppendChild('RiseProgressSignal')
MARK='userProperties:riseSignalWidened20261123'
TIMES=(0,160,320,480,640,800,960,1120,1240)
RISES=(0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112)

def _snapshot(stage):
    out=[]
    for p in Usd.PrimRange(stage.GetPrimAtPath(DISPLAY)):
        for a in p.GetAttributes():
            t=tuple(a.GetTimeSamples())
            if t:out.append((str(a.GetPath()),t,tuple(a.Get(Usd.TimeCode(v)) for v in t)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),out)

def _rect(view,projection,points):
    result=[]
    for p in points:
        q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
        if q[3]<=1e-6: raise RuntimeError('A display component is behind the camera.')
        result.append((float(q[0]/q[3]),float(q[1]/q[3])))
    return (min(x for x,y in result),max(x for x,y in result),min(y for x,y in result),max(y for x,y in result))

def _area_intersection(a,b):
    return max(0.,min(a[1],b[1])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[2],b[2]))

def _corners(box):
    lo,hi=box.GetMin(),box.GetMax()
    return [Gf.Vec3d(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]

def _bbox(stage,path,t):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Required display or deck is missing: '+str(path))
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
    return b

def preflight(stage,viewport=None):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    d=stage.GetPrimAtPath(DISPLAY);w=stage.GetPrimAtPath(WATER)
    if not d or not d.IsLoaded() or not w or stage.GetPrimAtPath(SIGNAL) or d.GetAttribute(MARK):raise RuntimeError('The display or water is missing, or the signal is already installed.')
    ops=UsdGeom.Xformable(d).GetOrderedXformOps()
    matches=[o.GetAttr() for o in ops if str(o.GetOpName())=='xformOp:scale:displaySize']
    if len(matches)!=1 or matches[0].GetTimeSamples() or matches[0].Get() is None:raise RuntimeError('Display size differs from expected.')
    scale=matches[0]; old=scale.Get()
    for x in scale.GetPropertyStack():
        if x.layer==stage.GetSessionLayer() and x.HasInfo('default'):raise RuntimeError('Display size is controlled by a session override.')
    water=w.GetAttribute('xformOp:translate')
    if not water or water.GetTimeSamples()!=list(map(float,TIMES)):raise RuntimeError('Water timeline differs from expected.')
    base=water.Get(0)
    if any(abs(water.Get(t)[1]-base[1]-v)>.002 for t,v in zip(TIMES,RISES)):raise RuntimeError('Water rise differs from the expected data.')
    if not viewport:raise RuntimeError('Open the intended waterfront viewport before updating the display.')
    try:view=Gf.Matrix4d(viewport.view); projection=Gf.Matrix4d(viewport.projection)
    except Exception as e:raise RuntimeError('The current viewport projection is unavailable.') from e
    if abs(view.GetDeterminant())<1e-12 or abs(projection.GetDeterminant())<1e-12:raise RuntimeError('Invalid viewport projection.')
    contexts=[]
    for t in (0,640,1120):
        cache=UsdGeom.XformCache(Usd.TimeCode(t));world=cache.GetLocalToWorldTransform(d)
        if abs(world.GetDeterminant())<1e-12:raise RuntimeError('Invalid display transform.')
        body=_corners(_bbox(stage,DISPLAY.AppendChild('Body'),t));deck=_rect(view,projection,_corners(_bbox(stage,Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck'),t)))
        existing=_rect(view,projection,body)
        if existing[0]<-1. or existing[1]>1. or existing[2]<-1. or existing[3]>1.:raise RuntimeError('Frame the whole display before widening it.')
        contexts.append((world,[world.GetInverse().Transform(p) for p in body],deck,existing))
    factor=None
    for f in (1.18,1.14,1.10,1.06,1.03):
        safe=True
        for world,local,deck,existing in contexts:
            changed=_rect(view,projection,[world.Transform(Gf.Vec3d(p[0]*f,p[1],p[2])) for p in local])
            oldarea=_area_intersection(existing,deck);newarea=_area_intersection(changed,deck)
            if changed[0]<-.985 or changed[1]>.985 or changed[2]<-.985 or changed[3]>.985 or newarea-oldarea>max(.006,oldarea*.15):safe=False;break
        if safe:factor=f;break
    if factor is None:raise RuntimeError('The display cannot be widened from this view without blocking the waterfront or leaving the frame; no changes made.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'display':d,'scale':scale,'old':old,'factor':factor,'snapshot':_snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore original stage. Do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(SIGNAL):raise RuntimeError('Display changed after preflight.')
    try:
        old=plan['old']
        if not plan['scale'].Set(type(old)(old[0]*plan['factor'],old[1],old[2])):raise RuntimeError('Cannot widen display.')
        UsdGeom.Xform.Define(stage,SIGNAL)
        material=UsdShade.Material.Define(stage,SIGNAL.AppendChild('SignalMaterial'))
        shader=UsdShade.Shader.Define(stage,SIGNAL.AppendPath('SignalMaterial/Surface'))
        shader.CreateIdAttr('UsdPreviewSurface')
        d=shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f)
        e=shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f)
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.5)
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        for t,r in zip(TIMES,RISES):
            # The red/orange progression encodes relative rise, not a claimed
            # danger classification. No time-based flashing or false labels.
            u=r/RISES[-1]; col=Gf.Vec3f(.04+.90*u,.65-.45*u,.75-.69*u)
            d.Set(col,Usd.TimeCode(t));e.Set(col*.6,Usd.TimeCode(t))
        for name,loc,size in [('Upper',(-25,326,18),(370,4,2)),('Left',(-216,190,18),(4,268,2)),('Right',(166,190,18),(4,268,2))]:
            cube=UsdGeom.Cube.Define(stage,SIGNAL.AppendChild(name));cube.CreateSizeAttr(1)
            cube.AddTranslateOp().Set(Gf.Vec3d(*loc));cube.AddScaleOp().Set(Gf.Vec3f(*size))
            if not UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(material):raise RuntimeError('Cannot bind signal material.')
        if not plan['display'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Cannot mark display change.')
        # Exclude the newly created signal when comparing existing samples.
        snap=_snapshot(stage);existing=[x for x in snap[-1] if not x[0].startswith(str(SIGNAL)+'/')]
        if snap[:3]!=plan['snapshot'][:3] or existing!=plan['snapshot'][-1]:raise RuntimeError('Existing display animation changed.')
    except Exception:
        rollback(stage,plan);raise
