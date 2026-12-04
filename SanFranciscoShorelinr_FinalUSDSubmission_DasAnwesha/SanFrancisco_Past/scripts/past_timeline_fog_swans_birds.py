"""Extend the past timeline, improve NVIDIA Flow fog, and add water/sky birds.

Run paused in the open past scene. Swans glide and gently bob as visual
animation; their model is not rigged. Gull wings are animated separately.
Fog is live NVIDIA Flow, so allow warm-up and use pre-roll for renders.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT='/Past_Wildlife_And_Fog_20261129'
FLOW='/Past_White_Flow_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'
HERE=Path(__file__).resolve().parent
SWAN=HERE.parent/'assets'/'swan'/'past_swan.usdc'
GULL=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Present\assets\Present_Seagull_2026.usda')
FLOW_HELPER=HERE/'past_slow_ocean_and_white_flow_fog.py'

def need(s,p):
    q=s.GetPrimAtPath(p)
    if not q:raise RuntimeError('Required scene component is missing: '+str(p))
    return q

def set_attr(s,p,n,value):
    a=need(s,p).GetAttribute(n)
    if not a or a.GetTimeSamples():raise RuntimeError('Flow setting differs from expected: '+p+'.'+n)
    a.Set(value)

def apply(stage,settings):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate past scene first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
    if stage.GetPrimAtPath(ROOT):print('The 400-frame timeline, fog and birds have already been added.');return
    if not SWAN.is_file() or not GULL.is_file():raise RuntimeError('A wildlife asset is missing; verify the past assets/swan folder and present gull asset.')
    if not settings:raise RuntimeError('NVIDIA Flow renderer settings are unavailable.')
    water=need(stage,OCEAN+'/Water');shader=need(stage,OCEAN+'/Looks/Ocean/Shader')
    motion=shader.GetAttribute('inputs:level_progressive_v_motion');phase=shader.GetAttribute('inputs:waves_phase');strength=shader.GetAttribute('inputs:waves_strength')
    if not motion or not phase or not strength:raise RuntimeError('The past ocean wave settings are missing.')
    if any(a.GetConnections() for a in (motion,phase,strength)):raise RuntimeError('Wave controls are connected; no changes made.')
    start=float(stage.GetStartTimeCode());end=max(float(stage.GetEndTimeCode()),start+400.);fps=float(stage.GetTimeCodesPerSecond())
    if fps<=0 or end<=start:raise RuntimeError('Invalid timeline.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);world=need(stage,'/World');all_boxes=[];front=[]
    for p in world.GetChildren():
        if not p.IsA(UsdGeom.Imageable) or UsdGeom.Imageable(p).ComputeVisibility()=='invisible':continue
        box=cache.ComputeWorldBound(p).ComputeAlignedRange()
        if box.IsEmpty():continue
        all_boxes.append(box)
        if p.GetName().startswith('Gardening__Park__Landscape'):front.append(box)
    if not front:raise RuntimeError('Load the foreground Gardening Park landscape assets first.')
    ocean_bounds=cache.ComputeWorldBound(water).ComputeAlignedRange()
    if ocean_bounds.IsEmpty():raise RuntimeError('Unable to determine the water surface.')
    level=float(ocean_bounds.GetMax()[1]);xmin=min(b.GetMin()[0] for b in front);xmax=max(b.GetMax()[0] for b in front);zmin=min(b.GetMin()[2] for b in front);zmax=max(b.GetMax()[2] for b in front)
    if not all(math.isfinite(x) for x in (level,xmin,xmax,zmin,zmax)):raise RuntimeError('Foreground bounds are invalid.')
    midx=(xmin+xmax)*.5;midz=(zmin+zmax)*.5;radius=max(800.,min(3500.,max(xmax-xmin,zmax-zmin)*.65))
    # Stay just beyond the foremost asset, on the ocean side.
    far_z=max(b.GetMax()[2] for b in all_boxes);swanz=far_z+230.;swanx=xmin-240.
    if swanz+150.>=ocean_bounds.GetMax()[2] or swanx-500.<=ocean_bounds.GetMin()[0]:raise RuntimeError('There is not enough water near the foreground to place the swans safely.')
    original_wave_tint=shader.GetAttribute('inputs:water_tint').Get();water_ops=[(a,a.GetTimeSamples(),[a.Get(t) for t in a.GetTimeSamples()]) for a in water.GetAttributes() if a.GetName().startswith('xformOp:')]
    before=layer.ExportToString();old_settings={k:settings.get(k) for k in ('/rtx/flow/enabled','/rtx/flow/rayTracedReflectionsEnabled','/rtx/flow/rayTracedTranslucencyEnabled')}
    try:
        if end!=stage.GetEndTimeCode():stage.SetEndTimeCode(end)
        # Repair either the existing system or install it if it was not saved.
        if not stage.GetPrimAtPath(FLOW):
            if not FLOW_HELPER.is_file():raise RuntimeError('The earlier Flow setup script is missing.')
            spec=importlib.util.spec_from_file_location('past_flow_setup',str(FLOW_HELPER));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);helper.apply(stage,settings)
        flow=need(stage,FLOW);pos=flow.GetAttribute('xformOp:translate')
        if not pos:raise RuntimeError('Flow bank has no position control.')
        pos.Set(Gf.Vec3d(midx,level+radius*.24,midz))
        for i in range(9):
            path=FLOW+'/Bank_%02d'%i;need(stage,path);ix=i%3;iz=i//3
            for name,value in (('position',Gf.Vec3f((ix-1)*radius*1.4,0,(iz-1)*radius*1.4)),('radius',float(radius)),('smoke',.32),('coupleRateSmoke',2.),('velocity',Gf.Vec3f(38,0,24)),('coupleRateVelocity',1.5)):
                set_attr(stage,path,name,value)
        sim=FLOW+'/flowSimulate';cloud=FLOW+'/flowRender/rayMarch/cloud'
        for path,name,val in ((sim,'densityCellSize',float(max(90.,min(300.,radius/12.)))),(sim,'simulateWhenPaused',True),(sim,'forceSimulate',True),(cloud,'densityMultiplier',.38),(cloud,'volumeBaseColor',Gf.Vec3f(1.,1.,1.)),(cloud,'ambientColor',Gf.Vec3f(.94,.96,1.)),(cloud,'ambientMultiplier',1.2),(cloud,'volumeColorMultiplier',1.1)):
            set_attr(stage,path,name,val)
        for key,value in (('/rtx/flow/enabled',True),('/rtx/flow/rayTracedReflectionsEnabled',False),('/rtx/flow/rayTracedTranslucencyEnabled',True)):settings.set(key,value)
        for a in (motion,phase):
            for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
        strength.Set(.20)
        for i in range(17):
            t=start+(end-start)*i/16.;v=math.sin(2*math.pi*i/16.)
            motion.Set(.06*v,Usd.TimeCode(t));phase.Set(.03*v,Usd.TimeCode(t))
        UsdGeom.Xform.Define(stage,ROOT)
        for i in range(2):
            path=ROOT+'/Swan_%d'%(i+1);p=UsdGeom.Xform.Define(stage,path);move=p.AddTranslateOp();yaw=p.AddRotateYOp()
            asset=UsdGeom.Xform.Define(stage,path+'/Model');asset.AddRotateXOp().Set(-90.);asset.AddScaleOp().Set(Gf.Vec3f(100,100,100));asset.GetPrim().GetReferences().AddReference(str(SWAN).replace('\\','/'))
            previous_angle=None
            for j in range(41):
                t=start+(end-start)*j/40.;a=2*math.pi*j/40.+i*.7; x=swanx-260*i+130*math.sin(a);z=swanz+85*math.cos(a)
                move.Set(Gf.Vec3d(x,level-27.+1.2*math.sin(2*a),z),Usd.TimeCode(t))
                angle=math.degrees(math.atan2(85*math.sin(a),130*math.cos(a)))
                if previous_angle is not None:
                    while angle-previous_angle>180.:angle-=360.
                    while angle-previous_angle< -180.:angle+=360.
                yaw.Set(float(angle),Usd.TimeCode(t));previous_angle=angle
        # Gull body and articulated wings come from the present-scene asset.
        for i in range(4):
            path=ROOT+'/Gull_%d'%(i+1);p=UsdGeom.Xform.Define(stage,path);move=p.AddTranslateOp();p.AddRotateYOp().Set(0.);p.AddScaleOp().Set(Gf.Vec3f(.7,.7,.7));p.GetPrim().GetReferences().AddReference(str(GULL).replace('\\','/'))
            wings=[]
            for side in ('Left','Right'):
                wing=UsdGeom.Xformable(need(stage,path+'/Wing_'+side));wings.append(wing.AddRotateXOp(opSuffix='flight'))
            y=max(level+450.,max(b.GetMax()[1] for b in front)+180.)+i*45.
            for j in range(81):
                t=start+(end-start)*j/80.;q=j/80.;x=midx-1500.+q*3000.+i*110.;z=midz+700.+i*100.
                move.Set(Gf.Vec3d(x,y+10*math.sin(q*4*math.pi+i),z),Usd.TimeCode(t));flap=18.*math.sin(2*math.pi*(t-start)/(fps*1.15)+i*.7)
                wings[0].Set(float(flap),Usd.TimeCode(t));wings[1].Set(float(-flap),Usd.TimeCode(t))
        if shader.GetAttribute('inputs:water_tint').Get()!=original_wave_tint:raise RuntimeError('Water color unexpectedly changed.')
        for a,t,v in water_ops:
            if a.GetTimeSamples()!=t or [a.Get(x) for x in t]!=v:raise RuntimeError('Water geometry unexpectedly changed.')
        print('Past timeline ends at frame %.1f; slower waves, stronger white Flow fog, two gliding swans and four flying gulls added. Scene not saved.'%end)
        print('Flow is live, not baked. Leave paused briefly to warm; use pre-roll for capture.')
    except Exception:
        for key,value in old_settings.items():
            try:
                if value is None:settings.destroy_item(key)
                else:settings.set(key,value)
            except Exception:pass
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        raise

if __name__=='__main__':
    import carb.settings,omni.usd,omni.timeline
    try:import omni.flowusd.scripts.commands
    except ImportError:raise RuntimeError('Enable NVIDIA Flow / omni.flowusd before running this script.')
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
