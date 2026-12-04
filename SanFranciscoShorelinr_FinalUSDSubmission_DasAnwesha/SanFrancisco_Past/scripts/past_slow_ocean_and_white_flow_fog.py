"""Slow the past ocean and add a broad white NVIDIA Flow fog bank.

Run in the open past scene, paused, with the NVIDIA Flow extension enabled.
Live Flow needs warm-up and is not a baked frame-zero cache. This does not save.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom

FUTURE=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd')
SOURCE='/Shoreline_Flow_Fog_20261126'
ROOT='/Past_White_Flow_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene component is missing: '+str(path))
    return p

def set_attr(stage,path,name,value):
    a=need(stage,path).GetAttribute(name)
    if not a or a.GetTimeSamples():raise RuntimeError('Expected a static Flow property: '+str(path)+'.'+name)
    if not a.Set(value):raise RuntimeError('Unable to update Flow property: '+name)

def apply(stage,settings):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):print('Slow waves and white Flow fog are already installed. No duplicate made.');return
    if not settings:raise RuntimeError('Flow renderer settings are not available.')
    if not FUTURE.is_file():raise RuntimeError('The future scene containing the Flow system was not found.')
    src=Usd.Stage.Open(str(FUTURE),Usd.Stage.LoadNone)
    if not src or not src.GetPrimAtPath(SOURCE) or not src.GetRootLayer().GetPrimAtPath(SOURCE):raise RuntimeError('The existing future NVIDIA Flow fog system is unavailable.')
    water=need(stage,OCEAN+'/Water');shader=need(stage,OCEAN+'/Looks/Ocean/Shader')
    motion=shader.GetAttribute('inputs:level_progressive_v_motion');phase=shader.GetAttribute('inputs:waves_phase');strength=shader.GetAttribute('inputs:waves_strength')
    if not motion or not phase or not strength or not motion.GetTimeSamples():raise RuntimeError('The expected animated ocean material was not found.')
    if any(a.GetConnections() for a in (motion,phase,strength)):raise RuntimeError('Ocean wave controls have connected inputs; no changes made.')
    start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
    if end<=start:raise RuntimeError('The animation range is invalid.')
    world=need(stage,'/World');cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);boxes=[]
    for p in world.GetChildren():
        if not p.IsA(UsdGeom.Imageable) or UsdGeom.Imageable(p).ComputeVisibility()=='invisible':continue
        if any(k in p.GetName().lower() for k in ('camera','light','water','ocean')):continue
        b=cache.ComputeWorldBound(p).ComputeAlignedRange()
        if not b.IsEmpty() and b.GetMax()[0]>b.GetMin()[0] and b.GetMax()[2]>b.GetMin()[2]:boxes.append(b)
    if not boxes:raise RuntimeError('Load the landscape before adding Flow fog.')
    xmin=min(b.GetMin()[0] for b in boxes);xmax=max(b.GetMax()[0] for b in boxes);zmin=min(b.GetMin()[2] for b in boxes);zmax=max(b.GetMax()[2] for b in boxes)
    if not all(math.isfinite(v) for v in (xmin,xmax,zmin,zmax)):raise RuntimeError('The landscape bounds are invalid.')
    span=max(xmax-xmin,zmax-zmin)
    if span<10 or span>1000000:raise RuntimeError('The landscape is outside the expected scene scale.')
    radius=max(500.,min(12000.,span*.26));cell=max(100.,min(1500.,radius/8.))
    cx=(xmin+xmax)*.5;cz=(zmin+zmax)*.5
    waterbox=cache.ComputeWorldBound(water).ComputeAlignedRange()
    if waterbox.IsEmpty():raise RuntimeError('Cannot determine ocean height.')
    height=float(waterbox.GetMax()[1])+max(100.,radius*.06)
    existing=[]
    for p in stage.TraverseAll():
        if p.GetTypeName().startswith('Flow'):
            a=p.GetAttribute('layer')
            if a and a.Get() is not None:existing.append(int(a.Get()))
    flow_layer=max([0]+existing)+1
    original_tint=shader.GetAttribute('inputs:water_tint').Get();water_ops=[(a,a.GetTimeSamples(),[a.Get(t) for t in a.GetTimeSamples()]) for a in water.GetAttributes() if a.GetName().startswith('xformOp:')]
    before=layer.ExportToString();old_settings={};changed=[]
    try:
        if not Sdf.CopySpec(src.GetRootLayer(),Sdf.Path(SOURCE),layer,Sdf.Path(ROOT)):raise RuntimeError('Could not copy the Flow system.')
        flow=need(stage,ROOT);position=flow.GetAttribute('xformOp:translate')
        if not position:raise RuntimeError('Flow system position is missing.')
        position.Set(Gf.Vec3d(cx,height,cz))
        for name in ('WarmShorelineTune_20261126','WhiteWarmStart_20261126'):
            p=stage.GetPrimAtPath(ROOT+'/'+name)
            if p:stage.RemovePrim(p.GetPath())
        for i in range(8,9):
            if not Sdf.CopySpec(layer,Sdf.Path(ROOT+'/Bank_00'),layer,Sdf.Path(ROOT+'/Bank_%02d'%i)):raise RuntimeError('Could not extend the fog emitters.')
        for i in range(9):
            ix=i%3;iz=i//3;path=ROOT+'/Bank_%02d'%i
            values=(('position',Gf.Vec3f((ix-1)*(xmax-xmin)*.34,0,(iz-1)*(zmax-zmin)*.34)),('radius',float(radius)),('radiusIsWorldSpace',True),('smoke',.12),('coupleRateSmoke',1.5),('fuel',0.),('coupleRateFuel',0.),('temperature',0.),('coupleRateTemperature',0.),('burn',0.),('velocity',Gf.Vec3f(28.,0.,18.)),('coupleRateVelocity',1.3))
            for name,value in values:set_attr(stage,path,name,value)
        for p in Usd.PrimRange(flow):
            a=p.GetAttribute('layer')
            if a:a.Set(flow_layer)
        sim=ROOT+'/flowSimulate';adv=sim+'/advection';channel=adv+'/smoke';cloud=ROOT+'/flowRender/rayMarch/cloud'
        for path,name,value in ((sim,'densityCellSize',float(cell)),(sim,'enableLowPrecisionDensity',True),(sim,'simulateWhenPaused',True),(sim,'forceSimulate',True),(adv,'combustionEnabled',False),(adv,'buoyancyPerSmoke',0.),(adv,'buoyancyPerTemp',0.),(channel,'fade',.08),(channel,'damping',.08),(cloud,'enableCloudMode',True),(cloud,'densityMultiplier',.14),(cloud,'volumeBaseColor',Gf.Vec3f(1.,1.,1.)),(cloud,'ambientColor',Gf.Vec3f(.92,.94,.96)),(cloud,'ambientMultiplier',1.1),(cloud,'volumeColorMultiplier',1.),(cloud,'attenuationMultiplier',Gf.Vec3f(.65,.65,.65))):set_attr(stage,path,name,value)
        for a in (motion,phase):
            for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
        strength.Set(.20)
        for i in range(17):
            t=start+(end-start)*i/16.;v=math.sin(2*math.pi*i/16.)
            motion.Set(.025*v,Usd.TimeCode(t));phase.Set(.015*v,Usd.TimeCode(t))
        for key,value in (('/rtx/flow/enabled',True),('/rtx/flow/rayTracedReflectionsEnabled',False),('/rtx/flow/rayTracedTranslucencyEnabled',True)):
            old_settings[key]=settings.get(key);changed.append(key);settings.set(key,value)
        if shader.GetAttribute('inputs:water_tint').Get()!=original_tint:raise RuntimeError('Ocean tint unexpectedly changed.')
        for a,times,values in water_ops:
            if a.GetTimeSamples()!=times or [a.Get(t) for t in times]!=values:raise RuntimeError('Ocean position unexpectedly changed.')
        print('Subtle slower ocean motion and nine white NVIDIA Flow emitters installed. Scene not saved.')
        print('Let Flow warm up while paused, then play. Live fog is not baked and may need pre-roll after reopening.')
    except Exception:
        for key in reversed(changed):
            try:
                if old_settings[key] is None:settings.destroy_item(key)
                else:settings.set(key,old_settings[key])
            except Exception:pass
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        raise

if __name__=='__main__':
    import carb.settings,omni.usd,omni.timeline
    try:import omni.flowusd.scripts.commands
    except ImportError:raise RuntimeError('Enable the NVIDIA Flow / omni.flowusd extension, then run this script again.')
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
