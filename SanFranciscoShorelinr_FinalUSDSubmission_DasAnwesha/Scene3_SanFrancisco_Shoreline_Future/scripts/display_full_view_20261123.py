"""Reframe the whole waterfront and shift the sea-level display left.

Run from a paused scene. Creates a separate camera and does not save the stage.
The previous camera remains available in the camera menu.
"""
from pxr import Gf, Sdf, Usd, UsdGeom

CAMERA=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
DISPLAY=Sdf.Path('/SeaLevelDisplay_Installed')
WATERFRONT=Sdf.Path('/World/Waterfront_Reference_Models')
FRAMES=(0,310,620,930,1120,1240)
MARK='userProperties:fullViewDisplayShift20261123'

def _project(v,p,x):
    q=Gf.Vec4d(x[0],x[1],x[2],1)*v*p
    if q[3]<=1e-6: raise RuntimeError('An important object is behind the camera.')
    return (q[0]/q[3],q[1]/q[3])

def _points(stage,path,t):
    prim=stage.GetPrimAtPath(path)
    if not prim: raise RuntimeError('Missing scene object: '+str(path))
    r=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if r.IsEmpty(): raise RuntimeError('Unable to measure '+str(path))
    a,b=r.GetMin(),r.GetMax()
    return [Gf.Vec3d(x,y,z) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]

def _waterfront_points(stage,t):
    # The land-base support runs far beyond the public promenade; it is not a
    # walkable part of the waterfront and need not determine camera framing.
    group=stage.GetPrimAtPath(WATERFRONT)
    if not group: raise RuntimeError('Waterfront geometry is missing.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False)
    total=Gf.Range3d()
    for prim in group.GetChildren():
        if prim.GetName()=='Shore_land_base': continue
        image=UsdGeom.Imageable(prim)
        if image and image.ComputeVisibility(Usd.TimeCode(t))==UsdGeom.Tokens.invisible: continue
        b=cache.ComputeWorldBound(prim).ComputeAlignedRange()
        if not b.IsEmpty(): total.UnionWith(b)
    if total.IsEmpty(): raise RuntimeError('Unable to measure the waterfront.')
    a,b=total.GetMin(),total.GetMax()
    return [Gf.Vec3d(x,y,z) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]

def _rect(v,p,pts):
    a=[_project(v,p,x) for x in pts]
    return min(x[0] for x in a),max(x[0] for x in a),min(x[1] for x in a),max(x[1] for x in a)

def _inside(r): return min(r[0]+.97,.97-r[1],r[2]+.97,.97-r[3])>=0

def _zoom(p,z):
    v=[float(p[i][j]) for i in range(4) for j in range(4)]
    v[0]*=z;v[5]*=z
    return Gf.Matrix4d(*v)

def _waterfront_motion(stage):
    result=[]
    for prim in Usd.PrimRange(stage.GetPrimAtPath(WATERFRONT)):
        for a in prim.GetAttributes():
            times=tuple(a.GetTimeSamples())
            if times: result.append((str(a.GetPath()),times,tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),result)

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront and its viewport first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('The waterfront timeline differs from expected.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y: raise RuntimeError('The scene orientation differs from expected.')
    if stage.GetPrimAtPath(CAMERA): raise RuntimeError('The full waterfront camera already exists. Select it in the camera menu.')
    d=stage.GetPrimAtPath(DISPLAY); body=stage.GetPrimAtPath(DISPLAY.AppendChild('Body'))
    if not d or not body or d.GetAttribute(MARK): raise RuntimeError('The display is missing or this update has already been applied.')
    ops=UsdGeom.Xformable(d).GetOrderedXformOps()
    if [str(o.GetOpName()) for o in ops]!=['xformOp:translate:displayPlacement','xformOp:rotateY:displayPlacement','xformOp:scale:displaySize']: raise RuntimeError('The display transform differs from expected.')
    a=ops[0].GetAttr(); times=list(a.GetTimeSamples()); old=a.Get(); values=[a.Get(Usd.TimeCode(t)) for t in times]
    if old is None or any(x is None or (Gf.Vec3d(x)-Gf.Vec3d(old)).GetLength()>.001 for x in values): raise RuntimeError('The display position is animated unexpectedly.')
    if any(o.GetAttr().GetTimeSamples() for o in ops[1:]): raise RuntimeError('The display rotation or size is animated unexpectedly.')
    spec=root.GetAttributeAtPath(a.GetPath()); stack=a.GetPropertyStack()
    if not spec or not spec.HasInfo('default') or not stack or stack[0].layer!=root or list(root.ListTimeSamplesForPath(a.GetPath()))!=times: raise RuntimeError('The display position has unexpected layer opinions.')
    old_camera=Sdf.Path(str(viewport.camera_path)); camera=UsdGeom.Camera(stage.GetPrimAtPath(old_camera))
    if not camera or camera.GetProjectionAttr().Get()!=UsdGeom.Tokens.perspective: raise RuntimeError('Select the existing waterfront perspective camera.')
    view=Gf.Matrix4d(viewport.view); proj=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12 or abs(proj.GetDeterminant())<1e-12: raise RuntimeError('The current view is invalid.')
    source=camera.GetCamera(Usd.TimeCode(0)); world=view.GetInverse(); position=world.ExtractTranslation()
    right=world.TransformDir(Gf.Vec3d(1,0,0));right.Normalize()
    horizontal=Gf.Cross(world.TransformDir(Gf.Vec3d(0,0,-1)),Gf.Vec3d(0,1,0));horizontal.Normalize()
    parent=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(d.GetParent())
    if abs(parent.GetDeterminant())<1e-12: raise RuntimeError('The display parent transform is invalid.')
    boards=[_points(stage,DISPLAY,t) for t in FRAMES]
    waterfront=[_waterfront_points(stage,t) for t in FRAMES]
    baseline=[_rect(view,proj,pts) for pts in boards]
    center=sum(boards[0],Gf.Vec3d(0))/len(boards[0]);depth=-(Gf.Vec4d(*center,1)*view)[2]
    deriv=(_project(view,proj,center+horizontal*100)[0]-_project(view,proj,center)[0])/100.
    if depth<=0 or deriv<=1e-9: raise RuntimeError('Cannot determine camera-left direction.')
    # A fixed world-space shift is combined with a separate, wider camera.
    delta=horizontal*(-.16/deriv)
    if delta.GetLength()>3000: raise RuntimeError('The required display movement is too large.')
    candidates=[]
    for z in (1.,.95,.90,.85,.80,.75,.70,.65,.60,.55,.50,.45):
        for sx in (0.,.025,.05,.075,.10,.125,.15,.175,.20,.225,.25,.30,.35,.40):
            w=Gf.Matrix4d(world);w.SetTranslateOnly(position+right*(depth*sx));v=w.GetInverse();p=_zoom(proj,z)
            try:
                dr=[_rect(v,p,[x+delta for x in pts]) for pts in boards]
                wr=[_rect(v,p,pts) for pts in waterfront]
            except RuntimeError: continue
            if not all(_inside(r) for r in dr+wr): continue
            if any((r[0]+r[1])*.5 > (oldr[0]+oldr[1])*.5-.10 for r,oldr in zip(dr,baseline)): continue
            candidates.append((z,sx,w,dr,wr))
    if not candidates: raise RuntimeError('No full view kept the complete waterfront and moved the display left. No changes made.')
    z,sx,w,dr,wr=max(candidates,key=lambda x:(x[0],-x[1]))
    return {'stage':stage,'root':root,'before':root.ExportToString(),'viewport':viewport,'old_camera':old_camera,'source':source,'world':w,'zoom':z,'display':d,'attr':a,'old':old,'times':times,'values':values,'local':parent.GetInverse().TransformDir(delta),'baseline':baseline,'display_rects':dr,'waterfront_rects':wr,'motion':_waterfront_motion(stage)}

def rollback(stage,plan):
    plan['viewport'].camera_path=plan['old_camera']
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']: raise RuntimeError('Could not restore scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(CAMERA) or plan['display'].GetAttribute(MARK): raise RuntimeError('The scene changed after the check.')
    try:
        local=plan['local'];a=plan['attr']
        def shifted(v): return type(v)(*(v[i]+local[i] for i in range(3)))
        if not a.Set(shifted(plan['old'])): raise RuntimeError('Could not move the display.')
        for t,value in zip(plan['times'],plan['values']):
            if not a.Set(shifted(value),Usd.TimeCode(t)): raise RuntimeError('Could not shift a display position key.')
        if not plan['display'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Could not mark the display update.')
        camera=UsdGeom.Camera.Define(stage,CAMERA);camera.SetFromCamera(plan['source'])
        if not camera.GetFocalLengthAttr().Set(plan['source'].focalLength*plan['zoom']): raise RuntimeError('Could not set camera lens.')
        ops=camera.GetOrderedXformOps()
        if len(ops)!=1 or ops[0].GetOpType()!=UsdGeom.XformOp.TypeTransform or not ops[0].Set(plan['world']): raise RuntimeError('Could not set full waterfront camera.')
        if _waterfront_motion(stage)!=plan['motion']: raise RuntimeError('Waterfront animation changed.')
        plan['viewport'].camera_path=CAMERA
    except Exception:
        rollback(stage,plan);raise
    print('Created full waterfront camera and moved display left. Existing camera and waterfront animation are preserved.')
    print('Checked frames: '+', '.join(map(str,FRAMES))+'. Scene has not been saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();v=get_active_viewport();apply(s,preflight(s,v))
