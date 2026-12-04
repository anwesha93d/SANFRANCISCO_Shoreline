"""Red airborne drone indicators, planted scientist idle, upright shorter alert.

Run with playback paused in the existing future scene. Does not save the scene,
alter water data, change drone motion, or modify scientist hand animation.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdSkel, Vt

DRONES=(('/Future_Aerial_And_Manta_20261128/Survey_Drone','ForwardSensor'),
        ('/Future_Visible_Manta_Research_Robot_20261128/Craft','Sensor_Optic'))
MALE='/Separate_Scientist_Podium_20261126/Researcher_Male'
WATER='/World/Water'
RIG='/Future_Lightweight_Alert_Playback_Idle_Repair_20261129/ScreenRig'
MARK='/Future_Red_Indicators_Planted_Idle_Upright_Alert_20261129'
AMBER='SynchronizedAmberFlash_20261129'
RED='SynchronizedRedFlash_20261129'
LEG_NAMES=tuple(side+'_'+part for side in ('L','R') for part in ('Thigh','Calf','Foot','ToeBase'))

def material(stage,name,color,emission):
    m=UsdShade.Material.Define(stage,MARK+'/'+name)
    sh=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface')
    sh.CreateIdAttr('UsdPreviewSurface')
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.3)
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    return m

def needed(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Required scene item is missing: '+path)
    return p

def smooth(v):
    v=max(0.,min(1.,v));return v*v*(3.-2.*v)

def height(stage, drone, water, t):
    c=UsdGeom.XformCache(Usd.TimeCode(t))
    return float(c.GetLocalToWorldTransform(drone).ExtractTranslation()[1]-c.GetLocalToWorldTransform(water).ExtractTranslation()[1])

def apply(stage):
    if not stage: raise RuntimeError('Open the future waterfront scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit: raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):
        print('This drone, scientist and screen update is already applied. No changes made.')
        return
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-7: raise RuntimeError('Expected the Y-up centimeter future scene.')
    start,end,fps=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode()),float(stage.GetTimeCodesPerSecond())
    if not (end>start and fps>0): raise RuntimeError('Invalid scene timeline.')
    water=needed(stage,WATER); drones=[needed(stage,p) for p,_ in DRONES]
    lenses=[]
    for path,front in DRONES:
        group=[]
        for name in ['Blinking_Sensors_20261129/Lens_%d'%i for i in range(4)]+[front]:
            p=needed(stage,path+'/'+name)
            if not p.IsA(UsdGeom.Sphere) or p.IsInstanceProxy(): raise RuntimeError('Drone lens is not an editable sphere: '+str(p.GetPath()))
            r=UsdGeom.Sphere(p).GetRadiusAttr().Get()
            if not r or r<=0: raise RuntimeError('Invalid lens radius.')
            group.append((p,float(r)))
        lenses.append(group)
    male=needed(stage,MALE);pose=UsdSkel.Animation(needed(stage,MALE+'/StandingPose'))
    skeletons=[UsdSkel.Skeleton(p) for p in Usd.PrimRange(male) if p.IsA(UsdSkel.Skeleton)]
    if len(skeletons)!=1: raise RuntimeError('Expected exactly one male scientist skeleton; load the character first.')
    names=pose.GetJointsAttr().Get(); skel=skeletons[0]
    if not names or list(skel.GetJointsAttr().Get())!=list(names): raise RuntimeError('Scientist skeleton does not match the standing animation.')
    ids={str(j).split('/')[-1]:i for i,j in enumerate(names)}
    if any(n not in ids for n in LEG_NAMES): raise RuntimeError('A required leg joint is missing.')
    _,rest_q,_=UsdSkel.DecomposeTransforms(skel.GetRestTransformsAttr().Get())
    ra=pose.GetRotationsAttr();pose_keys=ra.GetTimeSamples()
    if len(pose_keys)<2: raise RuntimeError('Scientist animation has no time samples.')
    original=[Vt.QuatfArray(ra.Get(Usd.TimeCode(t))) for t in pose_keys]
    if any(len(q)!=len(names) for q in original): raise RuntimeError('Scientist joint data is incomplete.')
    rig=needed(stage,RIG);matrix=rig.GetAttribute('xformOp:transform');vis=UsdGeom.Imageable(rig).GetVisibilityAttr()
    if not matrix or not matrix.GetTimeSamples(): raise RuntimeError('The expected alert screen animation is missing.')
    geometries=[]
    for name in ('Panel','ScreenFrame','Lettering','InterfaceDetails'):
        p=needed(stage,RIG+'/'+name);a=p.GetAttribute('points')
        if not a or a.GetTimeSamples(): raise RuntimeError('Unexpected alert geometry; no changes made: '+name)
        geometries.append(a)
    panel=geometries[0].Get()
    if not panel or len(panel)!=4: raise RuntimeError('Expected a four-corner alert screen.')
    p0,p1,p3=Gf.Vec3d(panel[0]),Gf.Vec3d(panel[1]),Gf.Vec3d(panel[3])
    right=(p1-p0).GetNormalized(); up0=p3-p0; up=(up0-right*Gf.Dot(up0,right)).GetNormalized(); front=Gf.Cross(right,up).GetNormalized()
    if min(right.GetLength(),up.GetLength(),front.GetLength())<.9: raise RuntimeError('Invalid alert screen geometry.')
    points_before=[a.Get() for a in geometries]
    # Detect the first takeoff after landing using the drone's height relative
    # to the existing rising water. The small tolerance ignores water bobbing.
    times=[start+i*5. for i in range(int((end-start)/5.)+1)]+[end]
    ht=[height(stage,drones[0],water,t) for t in times]
    landed=next((i for i,h in enumerate(ht) if h<=22.),None)
    lift=next((i for i in range(landed+1,len(times)) if ht[i]>25. and ht[min(i+int(fps/5),len(ht)-1)]>40.),None) if landed is not None else None
    if lift is None: raise RuntimeError('Could not identify the drone landing and takeoff; no changes made.')
    close_end=max(start,times[lift]-.18*fps);close_start=max(start,close_end-.65*fps)
    keys=sorted(set(matrix.GetTimeSamples()+[start,end,close_start,close_end]))
    old_matrices=[matrix.Get(Usd.TimeCode(t)) for t in keys]
    old_vis=[vis.Get(Usd.TimeCode(t)) for t in keys]
    if any(m is None for m in old_matrices): raise RuntimeError('Alert screen transform is missing.')
    # Precompute changes in airborne status separately for each drone.
    blink_events={start,end};n=0;period=.85*fps;on_time=.27*fps
    while start+n*period<=end:
        t=start+n*period;blink_events.add(t)
        if t+on_time<=end: blink_events.add(t+on_time)
        n+=1
    events=[]
    for drone in drones:
        state=height(stage,drone,water,start)>100.; changes=[]
        for a,b in zip(times,times[1:]):
            v=height(stage,drone,water,b)>100.
            if v!=state:
                lo,hi=a,b
                for _ in range(12):
                    mid=(lo+hi)*.5
                    if (height(stage,drone,water,mid)>100.)==state:lo=mid
                    else:hi=mid
                changes.append(hi);state=v
        events.append(sorted(blink_events.union(changes)))
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        dim=material(stage,'DimLens',(.15,.035,.004),(.025,.005,.0005))
        amber=material(stage,'Amber', (1.,.47,.055),(3.5,1.12,.07))
        red=material(stage,'Red',(1.,.025,.015),(4.,.025,.012))
        for j,group in enumerate(lenses):
            for prim,radius in group:
                UsdShade.MaterialBindingAPI.Apply(prim).Bind(dim)
                overlays=[]
                for name,mat in ((AMBER,amber),(RED,red)):
                    path=str(prim.GetPath())+'/'+name
                    if stage.GetPrimAtPath(path): stage.RemovePrim(path)
                    sphere=UsdGeom.Sphere.Define(stage,path);sphere.CreateRadiusAttr(radius*1.04)
                    UsdShade.MaterialBindingAPI.Apply(sphere.GetPrim()).Bind(mat,UsdShade.Tokens.strongerThanDescendants)
                    v=sphere.CreateVisibilityAttr();v.Set(UsdGeom.Tokens.invisible);overlays.append(v)
                for t in events[j]:
                    # Sample immediately to the right of a threshold, avoiding
                    # floating-point ambiguity at a state transition.
                    tp=min(end,t+1e-4);airborne=height(stage,drones[j],water,tp)>100.
                    phase=(tp-start)%period;is_on=phase<on_time
                    for index,v in enumerate(overlays):
                        v.Set(UsdGeom.Tokens.inherited if is_on and airborne==(index==1) else UsdGeom.Tokens.invisible,Usd.TimeCode(t))
        for t,q in zip(pose_keys,original):
            current=Vt.QuatfArray(q);wave=math.sin(2.*math.pi*(t-start)/(fps*6.))
            for side,sign in (('L',1.),('R',-1.)):
                for part,factor in (('Thigh',.18),('Calf',-.32),('Foot',.14),('ToeBase',0.)):
                    i=ids[side+'_'+part];delta=Gf.Quatf(Gf.Rotation(Gf.Vec3d(1,0,0),factor*sign*wave).GetQuat())
                    current[i]=rest_q[i]*delta
            ra.Set(current,Usd.TimeCode(t))
        for attr,arr in zip(geometries,points_before):
            attr.Set(Vt.Vec3fArray([Gf.Vec3f(Gf.Dot(Gf.Vec3d(p),right),Gf.Dot(Gf.Vec3d(p),up),Gf.Dot(Gf.Vec3d(p),front)) for p in arr]))
        for t,m,was_visible in zip(keys,old_matrices,old_vis):
            r=Gf.Vec3d(m[0][0],0.,m[0][2]);scale=Gf.Vec3d(m[0][0],m[0][1],m[0][2]).GetLength()
            if r.GetLength()<1e-9: raise RuntimeError('Screen camera orientation is invalid.')
            r.Normalize();u=Gf.Vec3d(0,1,0);f=Gf.Cross(r,u).GetNormalized()
            shrink=1.-smooth((t-close_start)/max(close_end-close_start,1e-9));scale=max(.0001,scale*shrink)
            new=Gf.Matrix4d(r[0]*scale,r[1]*scale,r[2]*scale,0.,u[0]*scale,u[1]*scale,u[2]*scale,0.,f[0],f[1],f[2],0.,m[3][0],m[3][1],m[3][2],1.)
            matrix.Set(new,Usd.TimeCode(t))
            vis.Set(UsdGeom.Tokens.invisible if t>=close_end else was_visible,Usd.TimeCode(t))
        untouched=[i for i in range(len(names)) if i not in {ids[n] for n in LEG_NAMES}]
        if any(any(ra.Get(t)[i]!=old[i] for i in untouched) for t,old in zip(pose_keys,original)):
            raise RuntimeError('Unexpected change to a non-leg scientist joint.')
        print('Red airborne indicators, planted scientist idle, and upright early-closing alert are ready.')
        print('Detected takeoff near frame %.1f; alert closes by %.1f. Scene not saved.'%(times[lift],close_end))
    except Exception:
        if not layer.ImportFromString(before): raise RuntimeError('Could not restore the previous root layer; do not save.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
