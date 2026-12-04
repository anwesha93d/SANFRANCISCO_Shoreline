"""Improve water, position the displays, and move people toward open paving.

Pause playback and frame the shoreline from the water before running.
The large screen is positioned relative to the active viewport; save after
visually reviewing tree branches, screen position and pedestrian motion.
"""
from pathlib import Path
import importlib.util, math
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf,Vt

STORY='/World/Present_Water_Story_2026'
BOARD=STORY+'/Floating_Display'
PRIOR=STORY+'/Podium_And_Kiosk_2026'
KIOSK=PRIOR+'/Pavement_Kiosk'
MARK=STORY+'/Shoreline_Refinement_2026'
PEOPLE='/Present_Casual_Pedestrians_2026'
SIDEWALK='/World/HQ_free_long_sidewalk_3'

def project(view,projection,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
    if q[3]<=1e-8:return None
    return (float(q[0]/q[3]),float(q[1]/q[3]))

def run(stage,viewport):
    if not stage or not viewport:raise RuntimeError('Open the present scene and its shoreline viewport.')
    layer=stage.GetRootLayer();project_dir=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('This shoreline refinement is already present.')
    board=stage.GetPrimAtPath(BOARD);kiosk=stage.GetPrimAtPath(KIOSK);world=stage.GetPrimAtPath('/World');sidewalk=stage.GetPrimAtPath(SIDEWALK);water=stage.GetPrimAtPath('/World/Present_Water/Water_Surface');persons=stage.GetPrimAtPath(PEOPLE)
    shader=UsdShade.Shader(stage.GetPrimAtPath('/World/Present_Water/Ocean_Material/Shader'))
    if not all([board,kiosk,world,sidewalk,water,persons,shader]):raise RuntimeError('The previous podium, kiosk, pavement, pedestrians or water was not found. Run the preceding update first.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660:raise RuntimeError('Expected the existing 2026 timeline.')
    helper_path=project_dir/'scripts'/'add_casual_walking_people.py'
    if not helper_path.is_file():raise RuntimeError('The existing walking helper script is missing.')
    spec=importlib.util.spec_from_file_location('sidewalk_helper',str(helper_path));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    stage.Load(sidewalk.GetPath());surface=helper.surface_index(stage,sidewalk)
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);bounds=cache.ComputeWorldBound(sidewalk).ComputeAlignedBox();water_bounds=cache.ComputeWorldBound(water).ComputeAlignedBox()
    if bounds.IsEmpty() or water_bounds.IsEmpty():raise RuntimeError('Could not measure the pavement or water.')
    lo,hi=bounds.GetMin(),bounds.GetMax(); wlo,whi=water_bounds.GetMin(),water_bounds.GetMax()
    if hi[0]-lo[0]<3000 or hi[2]-lo[2]<400:raise RuntimeError('The sidewalk dimensions have changed.')
    # Find a view-relative location for the existing board: closer to the
    # active camera, toward the left, fully on screen, and over the water.
    try:view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
    except Exception as exc:raise RuntimeError('Could not read the active viewport camera.') from exc
    if abs(view.GetDeterminant())<1e-10 or abs(projection.GetDeterminant())<1e-10:raise RuntimeError('The viewport camera is invalid.')
    xf=UsdGeom.XformCache(Usd.TimeCode(0));board_world=xf.GetLocalToWorldTransform(board);parent_world=xf.GetLocalToWorldTransform(world)
    center=board_world.Transform(Gf.Vec3d(0,252,0));old_origin=board_world.ExtractTranslation();camera=view.GetInverse().ExtractTranslation();toward=Gf.Vec3d(camera[0]-center[0],0,camera[2]-center[2])
    right=view.GetInverse().TransformDir(Gf.Vec3d(1,0,0));right[1]=0
    if toward.GetLength()<100 or right.GetLength()<1e-8:raise RuntimeError('Frame the waterfront from the water before running.')
    right.Normalize();oldscreen=project(view,projection,center)
    points=[board_world.Transform(Gf.Vec3d(x,y,10)) for x in (-210,210) for y in (127,377)]
    old_pts=[project(view,projection,p) for p in points]
    oldwidth=max(p[0] for p in old_pts if p)-min(p[0] for p in old_pts if p) if all(old_pts) else 0
    choices=[]
    for amount in (.25,.35,.45,.55,.65,.75):
        for shift in (-1600,-1200,-800,-400,0,400,800,1200):
            delta=toward*amount+right*shift;origin=old_origin+delta
            if not (wlo[0]+160<origin[0]<whi[0]-160 and wlo[2]+160<origin[2]<whi[2]-160):continue
            rect=[project(view,projection,p+delta) for p in points]
            if not all(rect):continue
            x0=min(p[0] for p in rect);x1=max(p[0] for p in rect);y0=min(p[1] for p in rect);y1=max(p[1] for p in rect)
            mid=(x0+x1)/2;width=x1-x0
            if x0<-.96 or x1>-.03 or y0<-.95 or y1>.92 or width<max(.12,oldwidth*1.16):continue
            choices.append((abs(mid+.55)+abs(width-.30)*.4,delta))
    if not choices:raise RuntimeError('Could not place the board safely in the left of this view. Frame the shoreline like your first screenshot, then run again.')
    delta=min(choices,key=lambda x:x[0])[1];new_board=parent_world.GetInverse().Transform(old_origin+delta)
    boardtr=board.GetAttribute('xformOp:translate');ktr=kiosk.GetAttribute('xformOp:translate');krot=kiosk.GetAttribute('xformOp:rotateY')
    if not all([boardtr,ktr,krot]) or boardtr.GetTimeSamples():raise RuntimeError('The current display transforms are unexpected.')
    # Place kiosk midway along the walk on its waterside edge.
    kx=(lo[0]+hi[0])/2;kz=hi[2]-140;kh=surface(kx,kz);kpoint=Gf.Vec3d(kx,kh,kz)
    local_k=parent_world.GetInverse().Transform(kpoint)
    walkers=persons.GetAllChildren()
    if len(walkers)!=4:raise RuntimeError('Expected the four present-day pedestrians.')
    plans=[]
    for p in walkers:
        a=p.GetAttribute('xformOp:translate');samples=a.GetTimeSamples() if a else []
        if len(samples)<90:raise RuntimeError('A pedestrian path is incomplete: '+p.GetName())
        positions=[a.Get(Usd.TimeCode(t)) for t in samples]; maxz=max(x[2] for x in positions)
        dz=(hi[2]-235)-maxz
        dx=(kx-185-a.Get(Usd.TimeCode(180))[0]) if p.GetName()=='Walker_01_male' else 0
        shifted=[]
        for v in positions:
            x,z=v[0]+dx,v[2]+dz
            if not(lo[0]+100<x<hi[0]-100 and lo[2]+100<z<hi[2]-100):raise RuntimeError('A shifted walking route would leave the pavement.')
            h0=surface(v[0],v[2]);h1=surface(x,z);shifted.append(type(v)(x,v[1]+h1-h0,z))
        plans.append((p,a,samples,positions,shifted,dx,dz))
    man=next((x for x in plans if x[0].GetName()=='Walker_01_male'),None)
    if man is None:raise RuntimeError('The kiosk visitor is missing.')
    person,move,_,_,_,dx,dz=man; anim=stage.GetPrimAtPath(str(person.GetPath())+'/WalkAnimation');ar=anim.GetAttribute('rotations');joints=anim.GetAttribute('joints').Get();ids={str(j).split('/')[-1]:i for i,j in enumerate(joints)};yaw=person.GetAttribute('xformOp:rotateY')
    if any(n not in ids for n in ('Head','R_Upperarm','R_Forearm')) or not all([yaw,ar]):raise RuntimeError('The visitor has an unexpected skeleton.')
    base=Vt.QuatfArray(ar.Get(Usd.TimeCode(180)));start_yaw=float(yaw.Get(Usd.TimeCode(180)))
    stop_old=move.Get(Usd.TimeCode(180));stop=Gf.Vec3d(stop_old[0]+dx,stop_old[1]+surface(stop_old[0]+dx,stop_old[2]+dz)-surface(stop_old[0],stop_old[2]),stop_old[2]+dz)
    target_yaw=math.degrees(math.atan2(kx-stop[0],kz-stop[2]))-90
    kiosk_yaw=math.degrees(math.atan2(stop[0]-kx,stop[2]-kz))
    source_attr=shader.GetPrim().GetAttribute('info:mdl:sourceAsset');source_val=source_attr.Get() if source_attr else None
    if not source_val or not source_val.path.endswith('Water_Bright_Coastal_2026.mdl'):raise RuntimeError('The expected previous water material was not found.')
    source=project_dir/'assets'/'Water_Bright_Coastal_2026.mdl';dest=project_dir/'assets'/'Water_Light_Blue_2026.mdl'
    if not source.is_file():raise RuntimeError('The previous ocean material file is missing.')
    original=source.read_text(encoding='utf-8');old='material_emission(emission: edf(), intensity: color(0.f, 0.f, 0.f), mode: intensity_radiant_exitance)';new='material_emission(emission: ::df::diffuse_edf(), intensity: color(0.08f, 0.22f, 0.30f), mode: intensity_radiant_exitance)'
    if original.count(old)!=2:raise RuntimeError('The previous ocean material differs from the expected version.')
    bright=original.replace(old,new,1)
    if dest.exists() and dest.read_text(encoding='utf-8')!=bright:raise RuntimeError('A different light-blue water material already exists in assets.')
    before=layer.ExportToString();created=False
    try:
        if not dest.exists():dest.write_text(bright,encoding='utf-8');created=True
        boardtr.Set(new_board);ktr.Set(local_k);krot.Set(float(kiosk_yaw))
        for _,a,ts,oldpos,newpos,_,_ in plans:
            for t,v in zip(ts,newpos):a.Set(v,Usd.TimeCode(t))
            a.Set(newpos[0])
        for t in yaw.GetTimeSamples():
            if t>180:yaw.ClearAtTime(t)
        for t,v in ((180,start_yaw),(215,target_yaw),(660,target_yaw)):yaw.Set(float(v),Usd.TimeCode(t))
        def smooth(x):x=max(0.,min(1.,x));return x*x*(3.-2.*x)
        def pulse(t,a,b,c,d):return smooth((t-a)/(b-a))*(1-smooth((t-c)/(d-c)))
        for t in ar.GetTimeSamples():
            if t>180:ar.ClearAtTime(t)
        for t in range(182,661,2):
            g=pulse(t,205,245,300,345)+.9*pulse(t,390,430,480,525);q=Vt.QuatfArray(base)
            for joint,axis,degrees in (('Head',(1,0,0),-13),('R_Upperarm',(1,0,0),55),('R_Upperarm',(0,0,1),-22),('R_Forearm',(1,0,0),-48)):
                q[ids[joint]]=q[ids[joint]]*Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),degrees*g).GetQuat())
            ar.Set(q,Usd.TimeCode(t))
        source_attr.Set(Sdf.AssetPath('./assets/'+dest.name))
        UsdGeom.Scope.Define(stage,MARK).GetPrim().CreateAttribute('userProperties:notes',Sdf.ValueTypeNames.String,custom=True).Set('Person paths shifted toward the waterside. Inspect tree branches visually; tree assets may not be loaded for automatic clearance. Water emission is a visual adjustment.')
    except Exception as exc:
        ok=layer.ImportFromString(before)
        if created:
            try:dest.unlink()
            except OSError:pass
        if not ok:raise RuntimeError('Could not restore the scene after an error; do not save.') from exc
        raise
    print('Podium moved closer to the left of the current view; kiosk moved to the middle waterside edge.')
    print('Walker turns and gestures; all four walking paths moved toward the open side. Review tree clearance before saving.')
    print('Water uses a lighter blue material. Play the timeline to review; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage(),get_active_viewport())
