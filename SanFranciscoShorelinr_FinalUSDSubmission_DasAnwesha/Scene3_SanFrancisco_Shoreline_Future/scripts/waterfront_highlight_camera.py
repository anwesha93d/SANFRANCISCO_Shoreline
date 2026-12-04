"""Prepare a reversible waterfront-focused camera without moving scene objects.

The active perspective view is used to search for a modest camera dolly and
focal-length change. The meter, deck, and at least one complete bridge tower
must remain in view at both ends. No camera is added if no safe view is found.
"""
from pxr import Gf, Sdf, Usd, UsdGeom

CAMERA = Sdf.Path('/Waterfront_Highlight_Camera')
DECK = Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
METER = Sdf.Path('/SeaLevelDisplay_Installed/Body')
BRIDGE = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
WATER = Sdf.Path('/World/Water')
FRAMES = (0, 560, 1120)

def _bounds(stage,path,t):
    prim=stage.GetPrimAtPath(path)
    if not prim: raise RuntimeError('Required waterfront object is missing: '+str(path))
    box=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if box.IsEmpty(): raise RuntimeError('Cannot measure '+str(path))
    return box

def _corners(box):
    lo,hi=box.GetMin(),box.GetMax()
    return [Gf.Vec3d(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]

def _project(view,proj,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*proj
    if q[3]<=1e-6: raise RuntimeError('A key scene object is behind the active camera.')
    return (float(q[0]/q[3]),float(q[1]/q[3]))

def _rect(view,proj,points):
    p=[_project(view,proj,v) for v in points]
    return (min(v[0] for v in p),max(v[0] for v in p),min(v[1] for v in p),max(v[1] for v in p))

def _inside(r,limit=.97):
    return r[0]>=-limit and r[1]<=limit and r[2]>=-limit and r[3]<=limit

def _overlap(a,b):
    return max(a[0],b[0]) < min(a[1],b[1]) and max(a[2],b[2]) < min(a[3],b[3])

def _projection_zoom(p,z):
    v=[float(p[i][j]) for i in range(4) for j in range(4)]
    v[0]*=z;v[5]*=z
    return Gf.Matrix4d(*v)

def _motion(stage):
    out=[]
    for path,name in ((WATER,'xformOp:translate'),(BRIDGE,'xformOp:translate'),(DECK,'xformOp:translate'),(Sdf.Path('/SeaLevelDisplay_Installed'),'xformOp:translate:displayPlacement')):
        p=stage.GetPrimAtPath(path);a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Expected waterfront animation is missing: '+str(path))
        ts=tuple(a.GetTimeSamples());out.append((str(a.GetPath()),ts,a.Get(),tuple(a.Get(Usd.TimeCode(t)) for t in ts)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),out)

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront and its viewport first.')
    root=stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer()!=root: raise RuntimeError('Select the editable root layer.')
    if stage.GetPrimAtPath(CAMERA): raise RuntimeError('The highlight camera already exists; select it from the camera menu.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y: raise RuntimeError('Expected a Y-up waterfront scene.')
    try:
        old_camera_path=Sdf.Path(str(viewport.camera_path));view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
    except Exception as e: raise RuntimeError('The active viewport camera is unavailable: '+str(e))
    current=UsdGeom.Camera(stage.GetPrimAtPath(old_camera_path))
    if not current or current.GetProjectionAttr().Get()!=UsdGeom.Tokens.perspective: raise RuntimeError('Use the waterfront perspective view first.')
    if abs(view.GetDeterminant())<1e-12 or abs(proj.GetDeterminant())<1e-12: raise RuntimeError('The viewport camera matrices are invalid.')
    source=current.GetCamera(Usd.TimeCode(0))
    if source.focalLength<=0: raise RuntimeError('The current camera lens is invalid.')
    camera_world=view.GetInverse();position=camera_world.ExtractTranslation()
    forward=camera_world.TransformDir(Gf.Vec3d(0,0,-1));forward.Normalize()
    right=camera_world.TransformDir(Gf.Vec3d(1,0,0));right.Normalize()
    up=camera_world.TransformDir(Gf.Vec3d(0,1,0));up.Normalize()
    deck=[_corners(_bounds(stage,DECK,t)) for t in FRAMES];meter=[_corners(_bounds(stage,METER,t)) for t in FRAMES]
    # Keep at least one tower's top and deck-level centre in view throughout.
    towers=[]
    for t in FRAMES:
        x=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(stage.GetPrimAtPath(BRIDGE))
        towers.append([x.Transform(Gf.Vec3d(k,0,z)) for k in (-640.,640.) for z in (65.,229.)])
    initial=[]
    for i in range(len(FRAMES)):
        dr=_rect(view,proj,deck[i]);mr=_rect(view,proj,meter[i])
        if not _inside(dr,1.01) or not _inside(mr,1.01): raise RuntimeError('Reframe the deck and meter fully in the current view, then try again.')
        initial.append((dr,mr))
    center=_bounds(stage,DECK,0).GetMidpoint()
    depth=-(Gf.Vec4d(center[0],center[1],center[2],1)*view)[2]
    if depth<=0: raise RuntimeError('The deck is behind the camera.')
    choices=[]
    for extra in (.80,.65,.50,.40,.30,.20,.10,0.):
        d=float(depth)*extra
        for growth in (1.25,1.20,1.15,1.10,1.07):
            zoom=(1+extra)*growth
            for sx in (0.,-.025,.025,-.05,.05,-.10,.10,-.16,.16):
                for sy in (0.,-.025,.025,-.05,.05):
                    world=Gf.Matrix4d(camera_world)
                    world.SetTranslateOnly(position-forward*d+right*(depth*sx)+up*(depth*sy))
                    nv=world.GetInverse();np=_projection_zoom(proj,zoom)
                    measured=[];good=True; visible_towers={0,1}
                    for i in range(len(FRAMES)):
                        try:
                            dr=_rect(nv,np,deck[i]);mr=_rect(nv,np,meter[i]);tp=[_project(nv,np,p) for p in towers[i]]
                        except RuntimeError:
                            good=False;break
                        if not _inside(dr,.98) or not _inside(mr,.98): good=False;break
                        # Do not introduce meter-over-deck overlap when there was none.
                        if not _overlap(*initial[i]) and _overlap(dr,mr): good=False;break
                        def tower_clear(k):
                            a,b=tp[2*k],tp[2*k+1]
                            if not all(abs(p[0])<.98 and abs(p[1])<.98 for p in (a,b)):
                                return False
                            # A tower behind the meter is not a useful focal point.
                            mid=((a[0]+b[0])/2.,(a[1]+b[1])/2.)
                            return all(not (mr[0]<=p[0]<=mr[1] and mr[2]<=p[1]<=mr[3]) for p in (mid,b))
                        visible_towers &= {k for k in (0,1) if tower_clear(k)}
                        dw=dr[1]-dr[0];oldw=initial[i][0][1]-initial[i][0][0]
                        ma=(mr[1]-mr[0])*(mr[3]-mr[2]);oldm=(initial[i][1][1]-initial[i][1][0])*(initial[i][1][3]-initial[i][1][2])
                        if dw<oldw*1.06 or ma>oldm*1.20: good=False;break
                        measured.append((dr,mr))
                    if good and visible_towers:
                        choices.append((growth,extra,world,zoom,measured,abs(sx)+abs(sy)))
    if not choices:
        raise RuntimeError('No tighter view kept the deck, meter and a bridge tower visible. No changes made; try a small manual camera reframe.')
    growth,extra,world,zoom,measured,_=max(choices,key=lambda x:(x[0],x[1],-x[5]))
    actual_growth=min((r[0][1]-r[0][0])/(initial[i][0][1]-initial[i][0][0]) for i,r in enumerate(measured))
    return {'stage':stage,'root':root,'before':root.ExportToString(),'viewport':viewport,'old_camera':old_camera_path,'source':source,'world':world,'zoom':zoom,'growth':actual_growth,'motion':_motion(stage)}

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(CAMERA): raise RuntimeError('The view changed after the check.')
    try:
        camera=UsdGeom.Camera.Define(stage,CAMERA)
        camera.SetFromCamera(plan['source'])
        if not camera.GetFocalLengthAttr().Set(plan['source'].focalLength*plan['zoom']): raise RuntimeError('Could not set the camera lens.')
        ops=camera.GetOrderedXformOps()
        if len(ops)!=1 or ops[0].GetOpType()!=UsdGeom.XformOp.TypeTransform or not ops[0].Set(plan['world']):
            raise RuntimeError('Could not set the highlight view.')
        if _motion(stage)!=plan['motion']: raise RuntimeError('Waterfront animation changed unexpectedly.')
        plan['viewport'].camera_path=CAMERA
    except Exception as error:
        try: plan['viewport'].camera_path=plan['old_camera']
        except Exception: pass
        if not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
            raise RuntimeError('Could not restore scene. Do not save.') from error
        raise RuntimeError('No highlight view kept; previous scene restored. '+str(error)) from error
    print('Created Waterfront_Highlight_Camera. Deck width increases about %.0f%% in the checked view.'%((plan['growth']-1)*100))
    print('Previous camera: %s. Select it in the viewport camera menu to return.'%plan['old_camera'])
    print('Review frames 0 and 1120. Scene was not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before changing the view.')
    stage=omni.usd.get_context().get_stage();viewport=get_active_viewport()
    apply(stage,preflight(stage,viewport))
