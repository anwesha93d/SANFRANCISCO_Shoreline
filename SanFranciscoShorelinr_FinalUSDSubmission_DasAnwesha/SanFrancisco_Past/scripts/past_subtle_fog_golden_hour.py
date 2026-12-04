"""Soften the existing past Flow fog and light the sky at golden hour.

Run paused in SanFrancisco_Past.usd. The live Flow grid is cleared for a few
application updates, then allowed to rebuild with the gentler settings.
No landscape, wildlife, water or timeline animation is changed or saved.
"""
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT='/Past_White_Flow_Fog_20261129'
MARK='/Past_Subtle_Fog_Golden_Hour_20261129'
SKY=Path(__file__).resolve().parent.parent/'assets'/'qwantani_sunset_puresky_1k.hdr'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene item missing: '+path)
    return p

def set_static(stage,path,name,value):
    a=need(stage,path).GetAttribute(name)
    if not a or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Expected a static, unconnected property: '+path+'.'+name)
    if not a.Set(value):raise RuntimeError('Could not update: '+path+'.'+name)

def apply(stage,settings):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate past scene first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):print('Subtle Flow fog and golden-hour lighting are already set.');return None
    if not SKY.is_file():raise RuntimeError('The golden-hour HDR sky is missing: '+str(SKY))
    if not settings:raise RuntimeError('Flow renderer settings are unavailable.')
    need(stage,ROOT);need(stage,'/Environment/Sky');need(stage,'/Environment/DistantLight')
    sim=ROOT+'/flowSimulate';cloud=ROOT+'/flowRender/rayMarch/cloud';channel=ROOT+'/flowSimulate/advection/smoke'
    clear=need(stage,sim).GetAttribute('forceClear')
    if not clear or clear.GetTimeSamples() or clear.GetConnections():raise RuntimeError('Flow reset is unavailable or already animated.')
    for i in range(9):need(stage,ROOT+'/Bank_%02d'%i)
    sky=need(stage,'/Environment/Sky');sun=need(stage,'/Environment/DistantLight')
    for prim,name in ((sky,'inputs:texture:file'),(sky,'inputs:exposure'),(sun,'inputs:exposure'),(sun,'inputs:colorTemperature'),(sun,'inputs:enableColorTemperature'),(sun,'xformOp:rotateXYZ')):
        a=prim.GetAttribute(name)
        if not a or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Existing lighting is animated or connected: '+str(prim.GetPath())+'.'+name)
    before=layer.ExportToString();previous_flow=settings.get('/rtx/flow/enabled')
    try:
        UsdGeom.Scope.Define(stage,MARK)
        # Keep a broad cross of emitters; avoid the densest corner overlaps.
        for i in range(9):
            path=ROOT+'/Bank_%02d'%i
            set_static(stage,path,'enabled',i in (1,3,4,5,7))
            set_static(stage,path,'smoke',.12)
            radius=need(stage,path).GetAttribute('radius').Get()
            set_static(stage,path,'radius',float(radius*.8))
        for path,name,val in ((cloud,'densityMultiplier',.055),(cloud,'volumeBaseColor',Gf.Vec3f(1.,.985,.96)),(cloud,'ambientColor',Gf.Vec3f(.96,.95,.92)),(cloud,'ambientMultiplier',1.0),(channel,'fade',.30),(sim,'simulateWhenPaused',True),(sim,'forceSimulate',True)):
            set_static(stage,path,name,val)
        set_static(stage,'/Environment/Sky','inputs:texture:file',Sdf.AssetPath(str(SKY).replace('\\','/')))
        set_static(stage,'/Environment/Sky','inputs:exposure',9.0)
        set_static(stage,'/Environment/DistantLight','inputs:enableColorTemperature',True)
        set_static(stage,'/Environment/DistantLight','inputs:colorTemperature',4300.)
        set_static(stage,'/Environment/DistantLight','inputs:exposure',9.1)
        set_static(stage,'/Environment/DistantLight','xformOp:rotateXYZ',Gf.Vec3f(-155.,25.,0.))
        settings.set('/rtx/flow/enabled',True)
        # forceClear is a transient control: the caller releases it after Kit
        # has processed application updates, rather than leaving it enabled.
        clear.Set(True)
        print('Subtle white Flow fog and golden-hour sky are ready. Clearing the previous fog buildup; scene not saved.')
        return clear
    except Exception:
        try:
            if previous_flow is None:settings.destroy_item('/rtx/flow/enabled')
            else:settings.set('/rtx/flow/enabled',previous_flow)
        except Exception:pass
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save the scene.')
        raise

if __name__=='__main__':
    import asyncio,carb.settings,omni.usd,omni.timeline,omni.kit.app
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    clear=apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
    if clear:
        async def release_flow_clear():
            try:
                for _ in range(3):await omni.kit.app.get_app().next_update_async()
            finally:
                if clear.IsValid():clear.Set(False)
            print('Old fog cleared. Allow the lighter fog to warm briefly, then play.')
        asyncio.ensure_future(release_flow_clear())
