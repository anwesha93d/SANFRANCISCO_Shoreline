"""Face the kiosk toward the water, improve the main view and animate seasons.

Run in Composer with playback paused and the waterfront in the active view.
Sun/sky changes are illustrative, not measured historical weather.
"""
from pathlib import Path
import importlib.util,math
from pxr import Usd,UsdGeom,UsdLux,UsdShade,Sdf,Gf

ROOT='/World/Present_Water_Story_2026'
BOARD=ROOT+'/Floating_Display'
KIOSK=ROOT+'/Podium_And_Kiosk_2026/Pavement_Kiosk'
MARK=ROOT+'/Seasonal_Display_2026'
PERSON='/Present_Casual_Pedestrians_2026/Walker_01_male'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
WALL='/World/Present_Digital_Glass_Wall'

def proj(view,projection,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
    return None if q[3]<=1e-8 else (float(q[0]/q[3]),float(q[1]/q[3]))

def run(stage,viewport):
    if not stage or not viewport:raise RuntimeError('Open the present scene and shoreline viewport.')
    root=stage.GetRootLayer();project_dir=Path(root.realPath).parent
    if Path(root.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=root:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('This seasonal display update is already present.')
    board=stage.GetPrimAtPath(BOARD);kiosk=stage.GetPrimAtPath(KIOSK);person=stage.GetPrimAtPath(PERSON);world=stage.GetPrimAtPath('/World');pavement=stage.GetPrimAtPath(SIDEWALK);water=stage.GetPrimAtPath('/World/Present_Water/Water_Surface')
    shader=UsdShade.Shader(stage.GetPrimAtPath('/World/Present_Water/Ocean_Material/Shader'));sun=stage.GetPrimAtPath('/Environment/DistantLight');sky=stage.GetPrimAtPath('/Environment/Sky')
    readings=[stage.GetPrimAtPath(WALL+'/Reading_%02d'%i) for i in range(11)]
    if not all([board,kiosk,person,world,pavement,water,shader,sun,sky]+readings):raise RuntimeError('The existing podium, water, lights, display or visitor was not found.')
    if not sun.IsA(UsdLux.DistantLight) or not sky.IsA(UsdLux.DomeLight):raise RuntimeError('The sun or sky has an unexpected type.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660 or abs(stage.GetTimeCodesPerSecond()-60)>1e-6:raise RuntimeError('Expected the original 0-660 timeline at 60 time codes per second.')
    vis=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings];frames=sorted(set(t for a in vis for t in a.GetTimeSamples()))
    if len(frames)!=11 or any([j for j,a in enumerate(vis) if a.Get(Usd.TimeCode(t))!='invisible']!=[i] for i,t in enumerate(frames)):raise RuntimeError('The monthly display timing differs from the expected 2026 data.')
    lightattrs=[sun.GetAttribute('inputs:exposure'),sun.GetAttribute('inputs:colorTemperature'),sun.GetAttribute('xformOp:rotateXYZ'),sky.GetAttribute('inputs:exposure'),sky.GetAttribute('inputs:colorTemperature')]
    if not all(lightattrs) or any(a.GetTimeSamples() or a.GetConnections() for a in lightattrs):raise RuntimeError('The sun or sky already has animated or connected controls; no changes made.')
    if not sun.GetAttribute('inputs:enableColorTemperature').Get() or not sky.GetAttribute('inputs:enableColorTemperature').Get():raise RuntimeError('Expected the sun and sky color temperature controls to be enabled.')
    helper=project_dir/'scripts'/'add_casual_walking_people.py'
    if not helper.is_file():raise RuntimeError('The existing walking helper script is missing.')
    spec=importlib.util.spec_from_file_location('walk_floor',str(helper));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    stage.Load(pavement.GetPath());surface=module.surface_index(stage,pavement)
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);bounds=bbox.ComputeWorldBound(pavement).ComputeAlignedBox();waterbox=bbox.ComputeWorldBound(water).ComputeAlignedBox()
    if bounds.IsEmpty() or waterbox.IsEmpty():raise RuntimeError('Could not measure the pavement and water.')
    lo,hi=bounds.GetMin(),bounds.GetMax();wlo,whi=waterbox.GetMin(),waterbox.GetMax()
    # Select a closer position to the left in the active camera view.
    try:view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
    except Exception as exc:raise RuntimeError('Could not read the active viewport camera.') from exc
    if abs(view.GetDeterminant())<1e-10 or abs(projection.GetDeterminant())<1e-10:raise RuntimeError('The viewport camera is invalid.')
    xf=UsdGeom.XformCache(Usd.TimeCode(0));bworld=xf.GetLocalToWorldTransform(board);wmat=xf.GetLocalToWorldTransform(world);origin=bworld.ExtractTranslation();center=bworld.Transform(Gf.Vec3d(0,252,0));camera=view.GetInverse().ExtractTranslation();toward=Gf.Vec3d(camera[0]-center[0],0,camera[2]-center[2]);right=view.GetInverse().TransformDir(Gf.Vec3d(1,0,0));right[1]=0
    if toward.GetLength()<100 or right.GetLength()<1e-8:raise RuntimeError('Frame the waterfront from the water before running.')
    right.Normalize();points=[bworld.Transform(Gf.Vec3d(x,y,10)) for x in (-210,210) for y in (127,377)];old=[proj(view,projection,p) for p in points]
    if not all(old):raise RuntimeError('The graph is behind the camera. Frame the waterfront and try again.')
    oldmid=(min(p[0] for p in old)+max(p[0] for p in old))/2;oldwidth=max(p[0] for p in old)-min(p[0] for p in old);choices=[]
    for distance in (.18,.28,.38,.48,.58,.68):
        for offset in (-1800,-1400,-1000,-600,-300,0,300,600):
            delta=toward*distance+right*offset;pos=origin+delta
            if not(wlo[0]+180<pos[0]<whi[0]-180 and wlo[2]+180<pos[2]<whi[2]-180):continue
            rect=[proj(view,projection,p+delta) for p in points]
            if not all(rect):continue
            x0=min(p[0] for p in rect);x1=max(p[0] for p in rect);y0=min(p[1] for p in rect);y1=max(p[1] for p in rect);mid=(x0+x1)/2;width=x1-x0
            if x0<-.96 or x1>-.02 or y0<-.95 or y1>.92 or mid>=oldmid-.05 or width<oldwidth*1.10:continue
            choices.append((abs(mid+.60)+.3*abs(width-.32),delta))
    if not choices:raise RuntimeError('Could not safely move the graph left and closer in this view. Frame the scene like the second screenshot and try again.')
    delta=min(choices,key=lambda v:v[0])[1];newboard=wmat.GetInverse().Transform(origin+delta)
    btr=board.GetAttribute('xformOp:translate');ktr=kiosk.GetAttribute('xformOp:translate');krot=kiosk.GetAttribute('xformOp:rotateY');move=person.GetAttribute('xformOp:translate');yaw=person.GetAttribute('xformOp:rotateY')
    if not all([btr,ktr,krot,move,yaw]) or btr.GetTimeSamples():raise RuntimeError('The existing display or visitor transform is unexpected.')
    # The waterside is +Z. Set screen normal +Z and keep the viewer on its
    # visible side, with enough room behind the glass edge to stand.
    kx=(lo[0]+hi[0])/2;kz=hi[2]-330;stopz=kz+165;kh=surface(kx,kz);local_k=wmat.GetInverse().Transform(Gf.Vec3d(kx,kh,kz))
    if not(lo[2]+100<kz<hi[2]-100 and lo[2]+100<stopz<hi[2]-100):raise RuntimeError('The turned kiosk or visitor would leave the pavement.')
    ts=move.GetTimeSamples();oldpos=[move.Get(Usd.TimeCode(t)) for t in ts];stop=move.Get(Usd.TimeCode(180))
    if len(ts)<90 or stop is None:raise RuntimeError('The visitor has an unexpected walking path.')
    dx=kx-stop[0];dz=stopz-stop[2];newpos=[]
    for v in oldpos:
        x,z=v[0]+dx,v[2]+dz
        if not(lo[0]+100<x<hi[0]-100 and lo[2]+100<z<hi[2]-100):raise RuntimeError('The adjusted visitor path leaves the pavement.')
        newpos.append(type(v)(x,v[1]+surface(x,z)-surface(v[0],v[2]),z))
    source=project_dir/'assets'/'Water_Soft_Gloss_20261126.mdl';dest=project_dir/'assets'/'Water_Visible_Blue_2026.mdl'
    if not source.is_file():raise RuntimeError('The original wave material is missing.')
    original=source.read_text(encoding='utf-8');oldspec='::df::specular_bsdf(color(0.80f, 0.80f, 0.80f), ::df::scatter_reflect_transmit, "")';newspec='::df::normalized_mix(::df::bsdf_component[2](::df::bsdf_component(0.70f, ::df::diffuse_reflection_bsdf(color(0.20f, 0.47f, 0.60f))), ::df::bsdf_component(0.30f, ::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, ""))))'
    if original.count(oldspec)!=1:raise RuntimeError('The source wave material is not the expected version.')
    newmdl=original.replace(oldspec,newspec)
    if dest.exists() and dest.read_text(encoding='utf-8-sig')!=newmdl:raise RuntimeError('A different water material already exists with that name.')
    source_attr=shader.GetPrim().GetAttribute('info:mdl:sourceAsset')
    if not source_attr or source_attr.GetConnections():raise RuntimeError('The water material source cannot be changed safely.')
    original_yaw=float(yaw.Get(Usd.TimeCode(180)));snapshot=root.ExportToString();created=False
    try:
        if not dest.exists():dest.write_text(newmdl,encoding='utf-8');created=True
        btr.Set(newboard);ktr.Set(local_k);krot.Set(0.)
        for t,v in zip(ts,newpos):move.Set(v,Usd.TimeCode(t))
        move.Set(newpos[0])
        for t in yaw.GetTimeSamples():
            if t>180:yaw.ClearAtTime(t)
        for t,v in ((180,original_yaw),(215,90.),(660,90.)):yaw.Set(float(v),Usd.TimeCode(t))
        source_attr.Set(Sdf.AssetPath('./assets/'+dest.name))
        # Mild illustrative daylight: cooler winter, brighter warmer summer.
        for i,t in enumerate(frames):
            summer=(1-math.cos(2*math.pi*i/12))/2
            vals=(9.12+.38*summer,6500.-700*summer,Gf.Vec3d(-105-8*summer,0,0),9.22+.28*summer,6250.-250*summer)
            for a,v in zip(lightattrs,vals):a.Set(v,Usd.TimeCode(t))
        for a in lightattrs:a.Set(a.Get(Usd.TimeCode(frames[-1])),Usd.TimeCode(660))
        # 30 time codes per second makes each 60-code month about two seconds.
        stage.SetTimeCodesPerSecond(30)
        prim=UsdGeom.Scope.Define(stage,MARK).GetPrim();prim.CreateAttribute('userProperties:notes',Sdf.ValueTypeNames.String,custom=True).Set('Illustrative January-November sun and sky; no historical weather data. Root timeline slowed to 30 time codes per second; original water-level samples preserved.')
    except Exception as exc:
        ok=root.ImportFromString(snapshot)
        if created:
            try:dest.unlink()
            except OSError:pass
        if not ok:raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Turned the kiosk and visitor; moved the large graph left and closer.')
    print('Added a lighter wave material and illustrative monthly sun/sky changes. Timeline slowed to 22 seconds.')
    print('Play and review camera framing, water, visitor and tree clearance before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage(),get_active_viewport())
