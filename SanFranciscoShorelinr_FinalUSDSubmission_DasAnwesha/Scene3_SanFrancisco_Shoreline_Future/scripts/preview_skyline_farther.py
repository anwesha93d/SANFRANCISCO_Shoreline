"""Recede and shrink the distant city and hill as complete grounded objects.

This preview is reversible and never saves the stage. Foreground rocks, the
waterfront, camera and animation are deliberately not moved.
"""
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom

CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
LAND=CITY.AppendPath('ColoredWaterfront/CoastalLand')
BANK=CITY.AppendPath('ColoredWaterfront/RaisedCoastalBank')
GROUND=CITY.AppendPath('ColoredWaterfront/CityGrounding')
BUILDINGS=CITY.AppendPath('ColoredWaterfront/CityPlacement')
ROCK=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
WATER=Sdf.Path('/World/Water')
MARK='userProperties:fartherSkyline20261123c'
SUFFIX='fartherSkyline20261123c'

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('skyline_depth_tools',str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing skyline measurement helper.')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _world_matrix(scale,anchor,delta):
    result=Gf.Matrix4d(1)
    result.SetScale(Gf.Vec3d(*scale))
    result.SetTranslateOnly(anchor+delta-result.TransformDir(anchor))
    return result

def _transformed_rect(helper,view,proj,box,matrix):
    p=[helper._project(view,proj,matrix.Transform(v)) for v in helper._corners(box)]
    return (min(q[0] for q in p),max(q[0] for q in p),min(q[1] for q in p),max(q[1] for q in p))

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront scene and its viewport.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the waterfront timeline from frame 0 to 1240.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter scene.')
    paths=(CITY,LAND,BANK,GROUND,BUILDINGS,ROCK,WATER)
    prims={path:stage.GetPrimAtPath(path) for path in paths}
    if any(not prims[p] or not prims[p].IsLoaded() for p in paths): raise RuntimeError('Load the skyline, land, hill and water before previewing.')
    if prims[CITY].GetAttribute(MARK) or prims[ROCK].GetAttribute(MARK): raise RuntimeError('This skyline preview is already applied.')
    view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12 or abs(proj.GetDeterminant())<1e-12: raise RuntimeError('The active viewport projection is unavailable.')
    cam=view.GetInverse();pos=cam.ExtractTranslation();forward=cam.TransformDir(Gf.Vec3d(0,0,-1));forward[1]=0
    if forward.GetLength()<.2: raise RuntimeError('Use the waterfront-facing camera.')
    forward.Normalize()
    h=_helper(); cache=UsdGeom.XformCache(0)
    citybox=h._bounds(prims[BUILDINGS],0);landbox=h._bounds(prims[LAND],0);bankbox=h._bounds(prims[BANK],0)
    rockbox=h._bounds(prims[ROCK],0);waterbox=h._bounds(prims[WATER],0)
    if any(Gf.Dot(b.GetMidpoint()-pos,forward)<=0 for b in (citybox,rockbox)): raise RuntimeError('Camera is not facing the distant city and hill.')
    ywater=waterbox.GetMax()[1]
    # Scale around the camera-facing edge, rather than pulling the skyline
    # towards its off-screen centre. Keep elevation anchored at the waterline.
    a,b=citybox.GetMin(),citybox.GetMax()
    anchor=Gf.Vec3d(min(max(pos[0],a[0]),b[0]),ywater,min(max(pos[2],a[2]),b[2]))
    rockmid=rockbox.GetMidpoint()
    rockanchor=Gf.Vec3d(rockmid[0],ywater,rockmid[2])
    lm=cache.GetLocalToWorldTransform(prims[LAND])
    pts=UsdGeom.Mesh(prims[LAND]).GetPointsAttr().Get()
    if not pts or len(pts)<4: raise RuntimeError('City shoreline outline is missing.')
    outline=[lm.Transform(Gf.Vec3d(p)) for p in pts[1:]]
    depths=[Gf.Dot(p,forward) for p in outline]
    limit=min(depths)+(max(depths)-min(depths))*.35
    near=[p for p,d in zip(outline,depths) if d<=limit and h._inside_water(p,waterbox,25.)]
    if not near: raise RuntimeError('The visible city shore has no measurable water contact.')
    original=[h._screen_rect(view,proj,box) for box in (citybox,rockbox)]
    if not all(h._intersects_frame(r) for r in original): raise RuntimeError('Frame the distant city and hill before previewing.')
    selected=None
    for amount in (400.,300.,200.,100.):
        delta=forward*amount
        citym=_world_matrix((.72,.92,.72),anchor,delta)
        rockm=_world_matrix((.8,.8,.8),rockanchor,delta)
        if any(not h._inside_water(citym.Transform(p),waterbox,20.) for p in near): continue
        rects=[_transformed_rect(h,view,proj,box,matrix) for box,matrix in ((citybox,citym),(rockbox,rockm))]
        ratios=[(r[1]-r[0])/(old[1]-old[0]) for r,old in zip(rects,original)]
        if not all(h._intersects_frame(r) for r in rects) or any(r>=.88 or r<=.4 for r in ratios): continue
        # Ground must continue through initial sea level, and land surface must
        # remain above the high-water surface, avoiding an artificial gap.
        bankmin=citym.Transform(Gf.Vec3d(0,bankbox.GetMin()[1],0))[1]
        landheight=citym.Transform(Gf.Vec3d(0,landbox.GetMax()[1],0))[1]
        highwater=h._bounds(prims[WATER],1120).GetMax()[1]
        if bankmin>ywater+3 or landheight<highwater+1: continue
        if not (rockm.Transform(Gf.Vec3d(0,rockbox.GetMin()[1],0))[1]<ywater<rockm.Transform(Gf.Vec3d(0,rockbox.GetMax()[1],0))[1]): continue
        selected=(amount,citym,rockm,ratios,landheight,highwater);break
    if not selected: raise RuntimeError('Cannot safely reduce the city and hill while keeping their shore and water aligned in this view.')
    entries=[]
    for path,matrix in ((CITY,selected[1]),(ROCK,selected[2])):
        p=prims[path];xf=UsdGeom.Xformable(p);ops=tuple(xf.GetOrderedXformOps())
        if xf.GetResetXformStack() or p.GetAttribute('xformOp:transform:'+SUFFIX) or any(o.GetAttr().GetTimeSamples() for o in ops):
            raise RuntimeError('Unexpected or animated background transform: '+str(path))
        for attr in [xf.GetXformOpOrderAttr()]+[o.GetAttr() for o in ops]:
            if any(spec.layer==stage.GetSessionLayer() and spec.HasInfo('default') for spec in attr.GetPropertyStack()):
                raise RuntimeError('A session override controls '+str(attr.GetPath()))
        parent=cache.GetLocalToWorldTransform(p.GetParent())
        if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('Background parent transform is not invertible.')
        entries.append((p,ops,parent*matrix*parent.GetInverse(),matrix))
    preserved={path:cache.GetLocalToWorldTransform(prims[path]) for path in (CITY,LAND,BANK,GROUND,BUILDINGS,ROCK)}
    return {'stage':stage,'root':root,'before':root.ExportToString(),'helper':h,
            'entries':entries,'preserved':preserved,'selected':selected,'viewport':viewport,
            'view':view,'projection':proj}

def apply(stage,plan):
    if stage!=plan['stage'] or any(p.GetAttribute(MARK) for p,_,_,_ in plan['entries']): raise RuntimeError('Background changed since preview preparation.')
    try:
        snapshot=plan['helper']._snapshot(stage)
        for p,old,local,_ in plan['entries']:
            xf=UsdGeom.Xformable(p);op=xf.AddTransformOp(opSuffix=SUFFIX)
            if not op.Set(local) or not xf.SetXformOpOrder([op]+list(old)): raise RuntimeError('Could not adjust '+str(p.GetPath()))
        cache=UsdGeom.XformCache(0)
        for path,before in plan['preserved'].items():
            after=cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))
            matrix=plan['selected'][2] if path==ROCK else plan['selected'][1]
            for q in (Gf.Vec3d(0),Gf.Vec3d(100,100,100)):
                if (after.Transform(q)-matrix.Transform(before.Transform(q))).GetLength()>.02:
                    raise RuntimeError('City buildings, ground or island did not move as expected: '+str(path))
        if plan['helper']._snapshot(stage)!=snapshot: raise RuntimeError('Waterfront placement or animation changed.')
        for p,_,_,_ in plan['entries']:
            if not p.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Could not record preview.')
    except Exception:
        rollback(stage,plan);raise
    amount,_,_,ratios,_,_=plan['selected']
    print('City and distant hill moved %.1f m back; projected widths are %.0f%% and %.0f%% of the original.'%(amount/100,ratios[0]*100,ratios[1]*100))
    print('Ground and foundations move with the city; the waterfront and animation remain unchanged. Preview only; scene not saved.')

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore previous scene; do not save.')
