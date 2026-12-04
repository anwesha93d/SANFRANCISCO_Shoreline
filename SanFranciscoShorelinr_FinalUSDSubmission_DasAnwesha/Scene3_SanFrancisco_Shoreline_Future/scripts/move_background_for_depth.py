"""Move the distant city and rocky island farther from the active view.

Only the two static background-root translations are changed. The city land,
buildings, and foundations move together. The foreground waterfront, camera,
water geometry, water/bridge/deck animation, and pedestrians are not changed.
Run from Composer while paused; this file never saves the user's scene.
"""
from pxr import Gf, Sdf, Usd, UsdGeom

CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
ROCK=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
WATER=Sdf.Path('/World/Water')
LAND=CITY.AppendPath('ColoredWaterfront/CoastalLand')
GROUND=CITY.AppendPath('ColoredWaterfront/CityGrounding')
PLACEMENT=CITY.AppendPath('ColoredWaterfront/CityPlacement')
MARK='userProperties:backgroundDepth20261122'

def _bounds(prim,t):
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(prim.GetPath()))
    return b

def _world(stage,path,t=0):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Missing scene object: '+str(path))
    return UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p)

def _snapshot(stage):
    names=[('/World/Water','xformOp:translate'),
      ('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader','inputs:level_progressive_v_motion'),
      ('/World/Golden_Gate_Bridge_Connected','xformOp:translate'),
      ('/World/Golden_Gate_Bridge_Connected','xformOp:scale'),
      ('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'),
      ('/SeaLevelDisplay_Installed','xformOp:translate:displayPlacement')]
    if stage.GetPrimAtPath('/SeaLevelBuoy_PhysX_Baked'):
        names.append(('/SeaLevelBuoy_PhysX_Baked','xformOp:translate'))
    for i in (1,2):
        p='/Concept_GoldenGate_LeverLift/TowerLever_%02d/LeverBeam'%i
        if stage.GetPrimAtPath(p): names.append((p,'xformOp:rotateX'))
    for name in ('Person_01_male','Person_02_female','Person_03_male','Person_04_female','Person_05_female'):
        p='/Waterfront_Pedestrian_Preview/'+name
        if stage.GetPrimAtPath(p): names.extend(((p,'xformOp:translate'),(p,'xformOp:rotateY')))
    out=[]
    for path,name in names:
        prim=stage.GetPrimAtPath(path);attr=prim.GetAttribute(name) if prim else None
        if not attr: raise RuntimeError('Expected scene property missing: '+path+'.'+name)
        times=tuple(attr.GetTimeSamples())
        out.append((path,name,attr.Get(),times,tuple(attr.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),tuple(out))

def _static_translation(stage,p):
    xf=UsdGeom.Xformable(p)
    ops=xf.GetOrderedXformOps() if xf else []
    ts=[o for o in ops if str(o.GetOpName())=='xformOp:translate']
    if len(ts)!=1 or str(ops[0].GetOpName())!='xformOp:translate':
        raise RuntimeError('Background translation differs from expected: '+str(p.GetPath()))
    if any(o.GetAttr().GetTimeSamples() for o in ops):
        raise RuntimeError('Background object has animated transforms: '+str(p.GetPath()))
    a=ts[0].GetAttr();value=a.Get()
    if value is None: raise RuntimeError('Background position is missing: '+str(p.GetPath()))
    for spec in a.GetPropertyStack():
        if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'):
            raise RuntimeError('A session override controls '+str(a.GetPath()))
    return a,value

def _project(view,proj,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1.)*view*proj
    if q[3]<=1e-7: raise RuntimeError('Background is behind the active view.')
    return float(q[0]/q[3]),float(q[1]/q[3])

def _corners(box,delta=Gf.Vec3d(0)):
    a,b=box.GetMin(),box.GetMax()
    return [Gf.Vec3d(x,y,z)+delta for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]

def _screen_rect(view,proj,box,delta=Gf.Vec3d(0)):
    p=[_project(view,proj,v) for v in _corners(box,delta)]
    return (min(v[0] for v in p),max(v[0] for v in p),min(v[1] for v in p),max(v[1] for v in p))

def _intersects_frame(r):
    return r[0]<.96 and r[1]>-.96 and r[2]<.96 and r[3]>-.96

def _within_water_near_edge(box,water,cam,delta):
    # The whole city/island is intentionally larger than the water. Check its
    # camera-nearest horizontal boundary, not its full bounding box.
    a,b=box.GetMin()+delta,box.GetMax()+delta
    w0,w1=water.GetMin(),water.GetMax()
    x=min(max(cam[0],a[0]),b[0]);z=min(max(cam[2],a[2]),b[2])
    return w0[0]+150<=x<=w1[0]-150 and w0[2]+150<=z<=w1[2]-150

def _inside_water(point,water,margin=0.):
    a,b=water.GetMin(),water.GetMax()
    return a[0]+margin<=point[0]<=b[0]-margin and a[2]+margin<=point[2]<=b[2]-margin

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront scene and its viewport first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront scene.')
    city=stage.GetPrimAtPath(CITY);rock=stage.GetPrimAtPath(ROCK);water=stage.GetPrimAtPath(WATER)
    land=stage.GetPrimAtPath(LAND);ground=stage.GetPrimAtPath(GROUND);placement=stage.GetPrimAtPath(PLACEMENT)
    if not all((city,rock,water,land,ground,placement)) or not city.IsLoaded() or not rock.IsLoaded():
        raise RuntimeError('Expected city, rocky hill or water is unavailable.')
    if city.GetAttribute(MARK) or rock.GetAttribute(MARK): raise RuntimeError('The background depth update is already installed.')
    if any(UsdGeom.Imageable(p).ComputeVisibility(Usd.TimeCode(0))==UsdGeom.Tokens.invisible for p in (city,rock,land)):
        raise RuntimeError('The expected city, land or rocky hill is hidden.')
    ca,cv=_static_translation(stage,city);ra,rv=_static_translation(stage,rock)
    try:
        view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
        camera_path=str(viewport.camera_path)
    except Exception as e: raise RuntimeError('The active viewport projection is unavailable: '+str(e))
    if abs(view.GetDeterminant())<1e-12 or abs(projection.GetDeterminant())<1e-12:
        raise RuntimeError('The active viewport projection is invalid.')
    cam=view.GetInverse();pos=cam.ExtractTranslation();forward=cam.TransformDir(Gf.Vec3d(0,0,-1))
    forward[1]=0.
    if forward.GetLength()<.2: raise RuntimeError('Use a forward-looking waterfront view, then try again.')
    forward.Normalize()
    # Avoid moving sideways or towards the waterfront if the camera points
    # away from both distant subjects.
    landbox=_bounds(land,0);rockbox=_bounds(rock,0);citybox=_bounds(placement,0);waterbox=_bounds(water,0)
    if any(Gf.Dot(b.GetMidpoint()-pos,forward)<=0 for b in (landbox,rockbox)):
        raise RuntimeError('The current view is not facing the city and rocky hill.')
    if not (rockbox.GetMin()[1] < waterbox.GetMax()[1] < rockbox.GetMax()[1]):
        raise RuntimeError('Rock/water height differs from the expected setup.')
    if not _within_water_near_edge(landbox,waterbox,pos,Gf.Vec3d(0)) or not _within_water_near_edge(rockbox,waterbox,pos,Gf.Vec3d(0)):
        raise RuntimeError('The visible shoreline or rock edge is already outside the water; inspect the view first.')
    # The camera-facing part of the actual land polygon, not merely its box,
    # must keep the same water coverage after translation.
    pts=UsdGeom.Mesh(land).GetPointsAttr().Get()
    if not pts or len(pts)<4: raise RuntimeError('The city shoreline outline is unavailable.')
    lm=UsdGeom.XformCache(0).GetLocalToWorldTransform(land)
    outline=[lm.Transform(Gf.Vec3d(p)) for p in pts[1:]]
    depths=[Gf.Dot(p,forward) for p in outline]
    lo,hi=min(depths),max(depths)
    near=[p for p,v in zip(outline,depths) if v <= lo+(hi-lo)*.30 and _inside_water(p,waterbox)]
    if not near: raise RuntimeError('The camera-facing shoreline has no measurable water contact.')
    initial=[_screen_rect(view,projection,b) for b in (citybox,rockbox)]
    if not all(_intersects_frame(r) for r in initial): raise RuntimeError('Frame the city and rocky hill in the active view, then try again.')
    chosen=None
    for amount in (1000.,800.,600.,400.):
        d=forward*amount
        if not _within_water_near_edge(landbox,waterbox,pos,d) or not _within_water_near_edge(rockbox,waterbox,pos,d): continue
        if any(not _inside_water(p+d,waterbox,25.) for p in near): continue
        new=[_screen_rect(view,projection,b,d) for b in (citybox,rockbox)]
        if not all(_intersects_frame(r) for r in new): continue
        # A very small apparent change is not useful; do not enlarge either.
        shrink=[(new[i][1]-new[i][0])/(initial[i][1]-initial[i][0]) for i in (0,1)]
        if any(v>=.995 or v<=.85 for v in shrink): continue
        chosen=(d,amount,shrink);break
    if chosen is None:
        raise RuntimeError('A safe subtle move could not preserve the visible shore in this view; no changes made.')
    delta,amount,shrink=chosen
    cache=UsdGeom.XformCache(0)
    parents=[cache.GetLocalToWorldTransform(p.GetParent()) for p in (city,rock)]
    if any(abs(m.GetDeterminant())<1e-9 for m in parents): raise RuntimeError('A background parent transform cannot be inverted.')
    local=[m.GetInverse().TransformDir(delta) for m in parents]
    preserved={p:_world(stage,p) for p in (LAND,GROUND,PLACEMENT,ROCK)}
    return {'stage':stage,'root':root,'before':root.ExportToString(),'city':city,'rock':rock,
      'attrs':(ca,ra),'values':(cv,rv),'local':local,'delta':delta,'amount':amount,'shrink':shrink,
      'preserved':preserved,'snapshot':_snapshot(stage),'camera_path':camera_path,
      'camera_world':cam,'view':view,'projection':projection,'viewport':viewport}

def apply(stage,plan):
    if stage!=plan['stage'] or plan['city'].GetAttribute(MARK) or plan['rock'].GetAttribute(MARK):
        raise RuntimeError('The background changed after checking it.')
    try:
        for attr,value,delta in zip(plan['attrs'],plan['values'],plan['local']):
            if not attr.Set(type(value)(*(value[i]+delta[i] for i in range(3)))):
                raise RuntimeError('Could not move '+str(attr.GetPath()))
        for p in (plan['city'],plan['rock']):
            if not p.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
                raise RuntimeError('Could not record the background adjustment.')
        for path,before in plan['preserved'].items():
            after=_world(stage,path)
            for point in (Gf.Vec3d(0),Gf.Vec3d(50,50,50)):
                actual=after.Transform(point)-before.Transform(point)
                if (actual-plan['delta']).GetLength()>.005:
                    raise RuntimeError('City/rock components did not move together: '+str(path))
        if _snapshot(stage)!=plan['snapshot']:
            raise RuntimeError('Waterfront placement or animation changed unexpectedly.')
        if str(plan['viewport'].camera_path)!=plan['camera_path']:
            raise RuntimeError('Active camera changed unexpectedly.')
    except Exception as e:
        if not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
            raise RuntimeError('Could not restore scene edits. Do not save.') from e
        raise RuntimeError('No changes kept; prior scene restored. '+str(e)) from e
    print('Moved the distant city and rocky hill %.1f m farther from this view.'%(plan['amount']/100.))
    print('City buildings, land and foundations remain together; waterfront and animation unchanged.')
    print('Review frames 0 and 1120 in the highlight camera. The scene was not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
