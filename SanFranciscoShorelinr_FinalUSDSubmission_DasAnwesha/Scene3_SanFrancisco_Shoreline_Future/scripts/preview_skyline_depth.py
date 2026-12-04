"""Reduce and recede the grounded city while retaining waterfront animation."""
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom

BASE=Path(__file__).resolve().parent
CITYROOT=Sdf.Path('/SanFrancisco_City_Backdrop')
COAST=CITYROOT.AppendChild('ColoredWaterfront')
CITY=COAST.AppendChild('CityPlacement')
LAND=COAST.AppendChild('CoastalLand')
GROUND=COAST.AppendChild('CityGrounding')
MARK='userProperties:skylineRecede20261123b'
FACTOR=.85

def _helper():
    spec=importlib.util.spec_from_file_location('city_depth_existing',str(BASE/'move_background_for_depth.py'))
    if not spec or not spec.loader: raise RuntimeError('Skyline helper is unavailable.')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module

def _bounds(p):
    b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure skyline '+str(p.GetPath()))
    return b

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront scene and its viewport.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected Y-up centimeter scene.')
    coast=stage.GetPrimAtPath(COAST); cityroot=stage.GetPrimAtPath(CITYROOT); land=stage.GetPrimAtPath(LAND); water=stage.GetPrimAtPath('/World/Water')
    if not all((coast,cityroot,land,water)) or coast.GetAttribute(MARK): raise RuntimeError('Skyline is unavailable or already adjusted.')
    cache=UsdGeom.XformCache(0); base=float(_bounds(land).GetMax()[1]); members=[]
    for path in [CITY,GROUND.AppendChild('CityTerrain')]+[GROUND.AppendChild('Foundation_%02d'%i) for i in range(5)]:
        p=stage.GetPrimAtPath(path); xf=UsdGeom.Xformable(p) if p else None
        if not xf or xf.GetResetXformStack() or p.GetAttribute('xformOp:transform:skylineDepth20261123b'): raise RuntimeError('Unexpected skyline transform: '+str(path))
        ops=xf.GetOrderedXformOps()
        if any(o.GetAttr().GetTimeSamples() for o in ops): raise RuntimeError('Skyline unexpectedly animated.')
        for a in [xf.GetXformOpOrderAttr()]+[o.GetAttr() for o in ops]:
            if any(s.layer==stage.GetSessionLayer() and s.HasInfo('default') for s in a.GetPropertyStack()): raise RuntimeError('A stronger layer controls the skyline.')
        parent=cache.GetLocalToWorldTransform(p.GetParent())
        if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('City parent cannot be inverted.')
        v=parent.TransformDir(Gf.Vec3d(0,1,0))
        if abs(v[0])+abs(v[2])>1e-5 or v[1]<=0: raise RuntimeError('Unexpected city orientation.')
        pivot=parent.GetInverse().Transform(Gf.Vec3d(0,base,0))[1]
        matrix=Gf.Matrix4d(1);matrix.SetScale(Gf.Vec3d(1,FACTOR,1));matrix.SetTranslateOnly(Gf.Vec3d(0,pivot*(1-FACTOR),0))
        members.append((p,tuple(ops),matrix,cache.GetLocalToWorldTransform(p)))
    bg=_helper(); attr,value=bg._static_translation(stage,cityroot)
    view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12 or abs(proj.GetDeterminant())<1e-12: raise RuntimeError('Viewport projection unavailable.')
    cam=view.GetInverse();pos=cam.ExtractTranslation();direction=cam.TransformDir(Gf.Vec3d(0,0,-1));direction[1]=0
    if direction.GetLength()<.2: raise RuntimeError('Use a forward-looking waterfront view.')
    direction.Normalize();waterbox=_bounds(water);landbox=_bounds(land);citybox=_bounds(stage.GetPrimAtPath(CITY))
    mat=cache.GetLocalToWorldTransform(land);points=UsdGeom.Mesh(land).GetPointsAttr().Get()
    if not points or len(points)<4: raise RuntimeError('Skyline shoreline geometry unavailable.')
    outline=[mat.Transform(Gf.Vec3d(v)) for v in points[1:]]
    depths=[Gf.Dot(p,direction) for p in outline];threshold=min(depths)+(max(depths)-min(depths))*.35
    near=[p for p,d in zip(outline,depths) if d<=threshold and bg._inside_water(p,waterbox)]
    if not near: raise RuntimeError('No measurable water contact at the city shore.')
    initial=bg._screen_rect(view,proj,citybox); delta=None
    for amount in (400.,300.,200.,100.):
        d=direction*amount;w0,w1=waterbox.GetMin(),waterbox.GetMax()
        if not bg._within_water_near_edge(landbox,waterbox,pos,d): continue
        if any(not (w0[0]+50<=p[0]+d[0]<=w1[0]-50 and w0[2]+50<=p[2]+d[2]<=w1[2]-50) for p in near): continue
        r=bg._screen_rect(view,proj,citybox,d)
        if bg._intersects_frame(r) and (r[1]-r[0])<(initial[1]-initial[0])*.998: delta=d;break
    if delta is None: raise RuntimeError('Cannot move skyline farther without losing safe shoreline contact in this view.')
    parent=cache.GetLocalToWorldTransform(cityroot.GetParent())
    if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('City parent cannot be inverted.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'coast':coast,'attr':attr,'value':value,'delta':delta,'local':parent.GetInverse().TransformDir(delta),'members':members,'base':base,'bg':bg}

def apply(stage,plan):
    if stage!=plan['stage'] or plan['coast'].GetAttribute(MARK): raise RuntimeError('Skyline changed after preflight.')
    try:
        snapshot=plan['bg']._snapshot(stage)
        v=plan['value'];d=plan['local']
        if not plan['attr'].Set(type(v)(*(v[i]+d[i] for i in range(3)))): raise RuntimeError('Cannot move city.')
        for p,old,m,before in plan['members']:
            xf=UsdGeom.Xformable(p);op=xf.AddTransformOp(opSuffix='skylineDepth20261123b')
            if not op.Set(m) or not xf.SetXformOpOrder([op]+list(old)): raise RuntimeError('Cannot reduce skyline.')
        cache=UsdGeom.XformCache(0)
        for p,old,m,before in plan['members']:
            after=cache.GetLocalToWorldTransform(p)
            for point in (Gf.Vec3d(0),Gf.Vec3d(100,100,100)):
                a=before.Transform(point);b=after.Transform(point)
                want=Gf.Vec3d(a[0]+plan['delta'][0],plan['base']+(a[1]-plan['base'])*FACTOR,a[2]+plan['delta'][2])
                if (b-want).GetLength()>.01: raise RuntimeError('Skyline and foundation no longer align.')
        if plan['bg']._snapshot(stage)!=snapshot: raise RuntimeError('Waterfront animation changed.')
        if not plan['coast'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Cannot mark skyline update.')
    except Exception:
        rollback(stage,plan);raise
    print('Receded skyline and reduced its height; foundations remain aligned.')

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']: raise RuntimeError('Restoration failed; do not save.')
