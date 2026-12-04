"""Refine the past wide shot: smooth larger swans, distant Flow, sky and birds.

Open the past scene with the intended wide view active and pause playback.
NVIDIA Flow must be enabled. No historical water data is created or altered.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Usd,UsdGeom,UsdShade,Vt

ROOT='/Past_Wide_Shot_Refinement_20261129'
SWANS='/Past_Cinematic_Swans_20261129'
WILD='/Past_Wildlife_And_Fog_20261129'
FLOW='/Past_White_Flow_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'
HELPER=Path(__file__).resolve().parent/'past_cinematic_sun_swans_fog.py'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene item is missing: '+path)
    return p

def smooth(q):
    q=max(0.,min(1.,q));return q*q*(3.-2.*q)

def static(stage,path,name,value):
    a=need(stage,path).GetAttribute(name)
    if not a or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Unexpected animated or missing property: '+path+'.'+name)
    a.Set(value)

def apply(stage,settings,camera_path=None):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate past scene first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):print('The wide-shot refinement is already applied.');return None
    if not HELPER.is_file():raise RuntimeError('The previous cinematic swan script is missing.')
    spec=importlib.util.spec_from_file_location('past_swan_surface_helper',str(HELPER));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    if not settings:raise RuntimeError('Flow renderer settings are unavailable.')
    water=need(stage,OCEAN+'/Water');sun=need(stage,'/Environment/DistantLight');sky=need(stage,'/Environment/Sky');flow=need(stage,FLOW)
    walking=need(stage,SWANS+'/WalkingSwan');swimming=need(stage,SWANS+'/WaterSwan');birds=[need(stage,WILD+'/Gull_%d'%i) for i in range(1,5)]
    start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
    if end<=start:raise RuntimeError('The scene timeline is invalid.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);wb=cache.ComputeWorldBound(water).ComputeAlignedRange()
    if wb.IsEmpty():raise RuntimeError('Cannot determine the ocean surface.')
    sea=float(wb.GetMax()[1]);world=need(stage,'/World');front=[];mountains=[]
    for p in world.GetChildren():
        if p.GetName().startswith('Gardening__Park__Landscape') or p.GetName().startswith('Hero_Mountain'):
            b=cache.ComputeWorldBound(p).ComputeAlignedRange()
            if b.IsEmpty():continue
            if p.GetName().startswith('Gardening__Park__Landscape'):front.append((p,b))
            else:mountains.append((p,b))
    if not front or not mountains:raise RuntimeError('Load the foreground landscape and distant mountains before running.')
    cam=stage.GetPrimAtPath(str(camera_path)) if camera_path else None
    frustum=UsdGeom.Camera(cam).GetCamera(Usd.TimeCode(start)).frustum if cam and cam.IsA(UsdGeom.Camera) else None
    def project(p):
        if not frustum:return None
        q=Gf.Vec4d(p[0],p[1],p[2],1.)*frustum.ComputeViewMatrix()*frustum.ComputeProjectionMatrix()
        return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
    samplers=[(b,helper.surface_sampler(stage,p,start)) for p,b in front]
    def sample(x,z):
        vals=[]
        for b,fn in samplers:
            lo,hi=b.GetMin(),b.GetMax()
            if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
                h=fn(x,z)
                if h is not None:vals.append(h)
        return max(vals) if vals else None
    target,bounds=max(front,key=lambda item:item[1].GetSize()[0]*item[1].GetSize()[2]);lo,hi=bounds.GetMin(),bounds.GetMax();options=[]
    for ix in range(1,8):
        for iz in range(1,8):
            x=lo[0]+(hi[0]-lo[0])*ix/8.;z=lo[2]+(hi[2]-lo[2])*iz/8.
            values=[sample(x+d,z) for d in (-60,-40,-20,0,20,40,60)]
            if any(v is None or v<sea+10 for v in values):continue
            span=max(values)-min(values)
            if span>20:continue
            view=project((x,values[3],z))
            if frustum and (not view or not (-.94<view[0]<.94 and -.85<view[1]<.70)):continue
            penalty=((view[0]-.35)**2+(view[1]+.25)**2)*20 if view else 0
            options.append((span+penalty,x,z))
    land=None
    for _,x,z in sorted(options):
        heights=[sample(x-60*math.cos(2*math.pi*j/40.),z) for j in range(41)]
        if any(h is None or h<sea+5 for h in heights):continue
        if max(abs(a-b) for a,b in zip(heights,heights[1:]))>8:continue
        land=(x,z,heights);break
    if not land:raise RuntimeError('No smooth walking route was found in this view. Frame the foreground landscape and run again.')
    x,z,heights=land;open_water=[]
    for dist in (300,500,800,1200,1700,2300):
        for angle in range(0,360,30):
            px=x+dist*math.cos(math.radians(angle));pz=z+dist*math.sin(math.radians(angle))
            if not (wb.GetMin()[0]+200<px<wb.GetMax()[0]-200 and wb.GetMin()[2]+200<pz<wb.GetMax()[2]-200):continue
            samples=[sample(px+dx,pz+dz) for dx,dz in ((0,0),(-100,0),(100,0),(0,-100),(0,100))]
            if any(h is not None and h>sea-5 for h in samples):continue
            view=project((px,sea,pz))
            if frustum and (not view or not (-.95<view[0]<.95 and -.9<view[1]<.75)):continue
            cost=dist+(abs(view[0]+.1)*100 if view else 0);open_water.append((cost,px,pz))
    if not open_water:raise RuntimeError('No nearby visible open-water position was found. Adjust the view and retry.')
    _,wx,wz=min(open_water)
    walking_model=need(stage,SWANS+'/WalkingSwan/Model');water_model=need(stage,SWANS+'/WaterSwan/Model')
    for model in (walking_model,water_model):
        a=model.GetAttribute('xformOp:scale')
        if not a or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Unexpected swan scale animation.')
    anim=next((p for p in Usd.PrimRange(walking_model) if p.GetTypeName()=='SkelAnimation'),None)
    if not anim:raise RuntimeError('The walking swan rig is unavailable.')
    clip=[]
    for name in ('rotations','translations','scales'):
        a=anim.GetAttribute(name)
        if not a or len(a.GetTimeSamples())<2:raise RuntimeError('Walking swan animation is incomplete.')
        sample_times=[start+(end-start)*j/100. for j in range(101)]
        clip.append((a,[(t,a.Get(start+(t-start)*.90)) for t in sample_times]))
    sunrot=sun.GetAttribute('xformOp:rotateXYZ');skyrot=sky.GetAttribute('xformOp:rotateXYZ')
    if not sunrot or not skyrot or sunrot.GetConnections() or skyrot.GetConnections():raise RuntimeError('Sun or sky orientation cannot be safely edited.')
    sunbase=sunrot.Get(Usd.TimeCode(start));skybase=skyrot.Get(Usd.TimeCode(start))
    if sunbase is None or skybase is None:raise RuntimeError('Sun or sky orientation is unavailable.')
    fb=need(stage,FLOW+'/flowSimulate').GetAttribute('forceClear')
    if not fb or fb.GetTimeSamples():raise RuntimeError('Flow reset is unavailable.')
    colors=(('/Environment/Sky','inputs:color',Gf.Vec3f(1.,.92,.80)),('/Environment/DistantLight','inputs:colorTemperature',3800.),('/Environment/DistantLight','inputs:enableColorTemperature',True),('/Environment/DistantLight','inputs:exposure',9.35))
    for path,name,v in colors:
        a=need(stage,path).GetAttribute(name)
        if not a or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Existing light parameter is animated: '+name)
    before=layer.ExportToString();old_flow=settings.get('/rtx/flow/enabled')
    try:
        UsdGeom.Scope.Define(stage,ROOT)
        for model in (walking_model,water_model):
            a=model.GetAttribute('xformOp:scale');v=a.Get();a.Set(Gf.Vec3f(v[0]*1.5,v[1]*1.5,v[2]*1.5))
        for attr,samples in clip:
            for t in attr.GetTimeSamples():attr.ClearAtTime(t)
            for t,value in samples:attr.Set(value,Usd.TimeCode(t))
        move=walking.GetAttribute('xformOp:translate');turn=walking.GetAttribute('xformOp:rotateY')
        for j,h in enumerate(heights):
            q=j/40.;t=start+(end-start)*q;move.Set(Gf.Vec3d(x-60*math.cos(2*math.pi*q),h+1.,z),Usd.TimeCode(t))
            if q<.4:angle=90.
            elif q<.6:angle=90.+180*smooth((q-.4)/.2)
            elif q<.9:angle=270.
            else:angle=270.+180*smooth((q-.9)/.1)
            turn.Set(float(angle),Usd.TimeCode(t))
        wmove=swimming.GetAttribute('xformOp:translate')
        for t in wmove.GetTimeSamples():
            v=wmove.Get(t);wmove.Set(Gf.Vec3d(wx,sea-42.+(v[1]-(sea-28.)),wz),Usd.TimeCode(t))
        top=max(b.GetMax()[1] for p,b in mountains)+350.
        for i,p in enumerate(birds):
            a=p.GetAttribute('xformOp:translate');samples=a.GetTimeSamples()
            if not samples:raise RuntimeError('A flying bird has no path.')
            old=[a.Get(t) for t in samples];cx=(old[0][0]+old[-1][0])*.5;cz=old[0][2];alt=max(top,old[0][1]+350.)+i*40.;heading=p.GetAttribute('xformOp:rotateY')
            if not heading:raise RuntimeError('A flying bird has no heading control.')
            wings=[need(stage,str(p.GetPath())+'/Wing_'+side).GetAttribute('xformOp:rotateX:flight') for side in ('Left','Right')]
            if not all(wings):raise RuntimeError('A flying bird has no wing animation.')
            previous_angle=None
            for t in samples:
                q=(t-start)/(end-start);ang=2*math.pi*q+i*.32
                a.Set(Gf.Vec3d(cx+700*math.cos(ang),alt+18*math.sin(ang),cz+250*math.sin(ang)),Usd.TimeCode(t))
                turn=math.degrees(math.atan2(-250*math.cos(ang),-700*math.sin(ang)))
                if previous_angle is not None:
                    while turn-previous_angle>180.:turn-=360.
                    while turn-previous_angle< -180.:turn+=360.
                heading.Set(float(turn),Usd.TimeCode(t));previous_angle=turn
                flap=18.*math.sin(2*math.pi*6*q+i*.7)
                wings[0].Set(float(flap),Usd.TimeCode(t));wings[1].Set(float(-flap),Usd.TimeCode(t))
        for attr in (sunrot,skyrot):
            for t in attr.GetTimeSamples():attr.ClearAtTime(t)
        for j in range(9):
            q=j/8.;t=start+(end-start)*q
            skyrot.Set(Gf.Vec3f(skybase[0],skybase[1]+18*q,skybase[2]),Usd.TimeCode(t))
            sunrot.Set(Gf.Vec3f(sunbase[0]-5*q,sunbase[1]+18*q,sunbase[2]),Usd.TimeCode(t))
        for path,name,value in colors:static(stage,path,name,value)
        # A bounded band runs laterally between the mountain front and the
        # foreground; the front of the spheres stays away from the camera.
        mtfront=max(b.GetMax()[2] for p,b in mountains);fgback=min(b.GetMin()[2] for p,b in front)
        if fgback-mtfront<1500:raise RuntimeError('There is not enough space for a distant fog bank.')
        bankz=mtfront+(fgback-mtfront)*.32;radius=min(1800.,(fgback-bankz-400.)*.8)
        if radius<400:raise RuntimeError('The distant fog bank would reach the foreground.')
        all_left=min(b.GetMin()[0] for p,b in mountains);all_right=max(b.GetMax()[0] for p,b in mountains)
        center=(max(all_left,x-7000.)+min(all_right,x+7000.))*.5
        need(stage,FLOW).GetAttribute('xformOp:translate').Set(Gf.Vec3d(center,sea+radius*.38,bankz))
        for i in range(9):
            path=FLOW+'/Bank_%02d'%i
            static(stage,path,'enabled',i<5)
            static(stage,path,'radius',float(radius))
            static(stage,path,'position',Gf.Vec3f((i-2)*radius*1.55,0,0))
            static(stage,path,'smoke',.19)
            static(stage,path,'velocity',Gf.Vec3f(65.,0.,10.))
        static(stage,FLOW+'/flowSimulate','densityCellSize',float(max(100.,radius/12.)))
        static(stage,FLOW+'/flowRender/rayMarch/cloud','densityMultiplier',.16)
        static(stage,FLOW+'/flowRender/rayMarch/cloud','volumeBaseColor',Gf.Vec3f(1.,.98,.93))
        static(stage,FLOW+'/flowSimulate/advection/smoke','fade',.22)
        settings.set('/rtx/flow/enabled',True);fb.Set(True)
        print('Larger swans, smoother walking, looping high birds, distant flowing fog, and moving golden-hour sun are ready. Scene not saved.')
        print('The sun and sky move across the shot; rewind returns them to the starting position.')
        return fb
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        if old_flow is None:settings.destroy_item('/rtx/flow/enabled')
        else:settings.set('/rtx/flow/enabled',old_flow)
        raise

if __name__=='__main__':
    import asyncio,carb.settings,omni.usd,omni.timeline,omni.kit.app
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    camera_path=None
    try:
        from omni.kit.viewport.utility import get_active_viewport
        vp=get_active_viewport();camera_path=vp.camera_path if vp else None
    except Exception:pass
    clear=apply(omni.usd.get_context().get_stage(),carb.settings.get_settings(),camera_path)
    if clear:
        async def release_flow():
            try:
                for _ in range(3):await omni.kit.app.get_app().next_update_async()
            finally:
                if clear.IsValid():clear.Set(False)
            print('Distant fog reset. Allow it to warm briefly before playback.')
        asyncio.ensure_future(release_flow())
