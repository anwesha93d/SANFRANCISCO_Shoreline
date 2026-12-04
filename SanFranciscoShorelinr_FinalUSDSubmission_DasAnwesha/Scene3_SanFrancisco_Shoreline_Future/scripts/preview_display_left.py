"""Move the sea-level display camera-left without changing its animation."""
from pxr import Gf, Sdf, Usd, UsdGeom

PATH=Sdf.Path('/SeaLevelDisplay_Installed')
MARK='userProperties:displayLeft20261123'
TIMES=(0,640,1120,1240)

def _snapshot(stage):
    d=stage.GetPrimAtPath(PATH);records=[]
    for p in Usd.PrimRange(d):
        for a in p.GetAttributes():
            if p.GetPath()==PATH and a.GetName()=='xformOp:translate:displayPlacement':continue
            t=tuple(a.GetTimeSamples())
            if t:records.append((str(a.GetPath()),t,tuple(a.Get(Usd.TimeCode(x)) for x in t)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),records)

def _project(view,projection,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
    if q[3]<=1e-7:raise RuntimeError('The display is behind the current view.')
    return (q[0]/q[3],q[1]/q[3])

def _corners(stage,body,t):
    cube=UsdGeom.Cube(body);size=float(cube.GetSizeAttr().Get())/2.
    if size<=0:raise RuntimeError('The display panel has an invalid size.')
    m=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(body)
    return [m.Transform(Gf.Vec3d(x,y,z)) for x in (-size,size) for y in (-size,size) for z in (-size,size)]

def preflight(stage,viewport):
    if not stage or not viewport:raise RuntimeError('Open the scene and waterfront view first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up centimeter stage.')
    d=stage.GetPrimAtPath(PATH);body=stage.GetPrimAtPath(PATH.AppendChild('Body'))
    if not d or not body or not body.IsA(UsdGeom.Cube) or d.GetAttribute(MARK):raise RuntimeError('Display missing or already moved.')
    if not stage.GetPrimAtPath(PATH.AppendChild('DisplaySupportMounts')):raise RuntimeError('Display supports are missing.')
    ops=UsdGeom.Xformable(d).GetOrderedXformOps()
    if [str(o.GetOpName()) for o in ops]!=['xformOp:translate:displayPlacement','xformOp:rotateY:displayPlacement','xformOp:scale:displaySize']:raise RuntimeError('Display transform differs from expected.')
    a=ops[0].GetAttr();times=list(a.GetTimeSamples());v=a.Get();vals=[a.Get(Usd.TimeCode(t)) for t in times]
    if v is None or any(x is None or (Gf.Vec3d(x)-Gf.Vec3d(v)).GetLength()>.001 for x in vals):raise RuntimeError('Display position is unexpectedly animated.')
    if any(o.GetAttr().GetTimeSamples() for o in ops[1:]):raise RuntimeError('Display rotation or size is animated.')
    stack=a.GetPropertyStack();spec=root.GetAttributeAtPath(a.GetPath())
    if not stack or stack[0].layer!=root or not spec or not spec.HasInfo('default') or list(root.ListTimeSamplesForPath(a.GetPath()))!=times:raise RuntimeError('Display translation has unexpected layer opinions.')
    parent=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(d.GetParent())
    if abs(parent.GetDeterminant())<1e-12:raise RuntimeError('Display parent transform is invalid.')
    try:view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
    except Exception as e:raise RuntimeError('Current viewport projection unavailable.') from e
    if abs(view.GetDeterminant())<1e-12 or abs(projection.GetDeterminant())<1e-12:raise RuntimeError('Current camera matrices are invalid.')
    forward=view.GetInverse().TransformDir(Gf.Vec3d(0,0,-1));right=Gf.Cross(forward,Gf.Vec3d(0,1,0))
    if right.GetLength()<1e-6:raise RuntimeError('Cannot determine camera-left direction.')
    right.Normalize();corners=[_corners(stage,body,t) for t in TIMES]
    center=sum(corners[0],Gf.Vec3d(0))/len(corners[0]);a0=_project(view,projection,center)[0]
    deriv=(_project(view,projection,center+right*100)[0]-a0)/100.
    if deriv<=1e-9:raise RuntimeError('Cannot determine safe camera-left movement.')
    selected=None
    for fraction in (.09,.07,.05,.03,.015):
        delta=right*(-2*fraction/deriv)
        if delta.GetLength()>3000:continue
        pts=[_project(view,projection,p+delta) for frame in corners for p in frame]
        if all(-.96<=x<=.96 and -.96<=y<=.96 for x,y in pts):selected=(fraction,delta);break
    if selected is None:raise RuntimeError('The display cannot move left without cropping; no changes made.')
    fraction,delta=selected;local=parent.GetInverse().TransformDir(delta)
    if abs(delta[1])>1e-7:raise RuntimeError('Display height would change.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'display':d,'attr':a,'old':v,'times':times,'values':vals,'local':local,'delta':delta,'fraction':fraction,'snapshot':_snapshot(stage)}

def rollback(stage,p):
    if stage!=p['stage'] or not p['root'].ImportFromString(p['before']) or p['root'].ExportToString()!=p['before']:raise RuntimeError('Could not restore the scene; do not save.')

def apply(stage,p):
    if stage!=p['stage'] or p['display'].GetAttribute(MARK):raise RuntimeError('Display changed after preflight.')
    try:
        d=p['local'];a=p['attr']
        def shifted(v):return type(v)(*(v[i]+d[i] for i in range(3)))
        if not a.Set(shifted(p['old'])):raise RuntimeError('Cannot move display.')
        for t,v in zip(p['times'],p['values']):
            if not a.Set(shifted(v),Usd.TimeCode(t)):raise RuntimeError('Cannot move display position key.')
        if not p['display'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Cannot mark display update.')
        if _snapshot(stage)!=p['snapshot']:raise RuntimeError('Existing display animation changed.')
    except Exception:
        rollback(stage,p);raise
    print('Display moved camera-left by approximately %.1f%% of view width.'%(100*p['fraction']))
