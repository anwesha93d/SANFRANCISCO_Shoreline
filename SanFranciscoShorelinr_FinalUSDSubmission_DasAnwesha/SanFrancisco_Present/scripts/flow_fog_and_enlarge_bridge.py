"""Copy the future scene's actual NVIDIA Flow fog and adjust the bridge.

Run in Omniverse on the open SanFrancisco_Present.usd. This keeps bridge
animation offsets and the digital wall, hides the earlier flat mist cards,
and leaves the USD unsaved for review. Flow is live, not a baked cache.
"""
from pathlib import Path
import math
from pxr import Usd,UsdGeom,Sdf,Gf

BRIDGE='/World/Golden_Gate_Bridge_Connected'
CITY='/SanFrancisco_City_Backdrop'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
FLOW='/Shoreline_Flow_Fog_20261126'
OLD_MIST='/Present_Shoreline_Mist_20261127'
FUTURE_DIR='Scene3_SanFrancisco_Shoreline_Future'
FUTURE_USD='SanFrancisco_Waterfront_Partial_Working_20261126.usd'

def run(stage, settings, camera_path=None):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Set the present USD root layer as Edit Target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimetre stage.')
    if stage.GetPrimAtPath(FLOW): raise RuntimeError('The Flow fog is already in this scene; no duplicate was added.')
    bridge=stage.GetPrimAtPath(BRIDGE);city=stage.GetPrimAtPath(CITY);world=stage.GetPrimAtPath('/World')
    if not all([bridge,city,world]): raise RuntimeError('The bridge, city, or World was not found.')
    stage.Load(bridge.GetPath())
    scale=bridge.GetAttribute('xformOp:scale');translation=bridge.GetAttribute('xformOp:translate')
    if not scale or not translation or scale.GetTimeSamples(): raise RuntimeError('Unexpected bridge transforms; no changes made.')
    sv=scale.Get();tv=translation.Get();samples=translation.GetTimeSamples()
    sample_values=[translation.Get(Usd.TimeCode(t)) for t in samples]
    if not sv or tv is None or any(v is None for v in sample_values): raise RuntimeError('Bridge transform data is incomplete.')
    camera=stage.GetPrimAtPath(str(camera_path)) if camera_path else None
    if not camera or not camera.GetAttribute('xformOp:rotateXYZ'):
        camera=stage.GetPrimAtPath('/OmniverseKit_Persp')
    if not camera or not camera.GetAttribute('xformOp:rotateXYZ'):
        raise RuntimeError('Could not read the perspective camera direction; keep the current Perspective view active.')
    rotation=camera.GetAttribute('xformOp:rotateXYZ').Get()
    if rotation is None: raise RuntimeError('Could not read the perspective camera rotation.')
    # Screen-left is the negative horizontal camera-right direction.
    yaw=math.radians(float(rotation[1]));right=Gf.Vec3d(math.cos(yaw),0,-math.sin(yaw))
    move_world=-right*400.0  # 4 m left, measured in stage centimetres.
    world_matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(world)
    move=world_matrix.GetInverse().TransformDir(move_world)
    future_path=Path(layer.realPath).parent.parent/FUTURE_DIR/FUTURE_USD
    if not future_path.is_file(): raise RuntimeError('The existing future scene is missing: '+str(future_path))
    future=Usd.Stage.Open(str(future_path),load=Usd.Stage.LoadNone)
    if not future or not future.GetRootLayer().GetPrimAtPath(FLOW): raise RuntimeError('Flow fog was not found in the future scene.')
    root_future=future.GetPrimAtPath(FLOW)
    emitters=[p for p in root_future.GetAllChildren() if p.GetTypeName()=='FlowEmitterSphere']
    cloud=future.GetPrimAtPath(FLOW+'/flowRender/rayMarch/cloud')
    if len(emitters)<5 or not cloud or not cloud.GetAttribute('enableCloudMode').Get(): raise RuntimeError('The future Flow fog is incomplete.')
    def bounds(p):
        c=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]);b=c.ComputeWorldBound(p).ComputeAlignedBox()
        if b.IsEmpty(): raise RuntimeError('Missing geometry: '+str(p.GetPath()))
        return b
    city_box=bounds(city);bridge_box=bounds(bridge)
    flow_x=root_future.GetAttribute('xformOp:translate').Get()[0]
    if not city_box.GetMax()[0]<flow_x<bridge_box.GetMin()[0]: raise RuntimeError('The copied Flow fog would not be between the city and bridge.')
    existing=[]
    for p in stage.TraverseAll():
        if p.GetTypeName().startswith('Flow'):
            a=p.GetAttribute('layer')
            if a and a.Get() is not None:existing.append(int(a.Get()))
    flow_layer=max([0]+existing)+1
    old_mist=stage.GetPrimAtPath(OLD_MIST)
    old_vis=UsdGeom.Imageable(old_mist).GetVisibilityAttr().Get() if old_mist else None
    changes=[('/rtx/flow/enabled',True),('/rtx/flow/rayTracedReflectionsEnabled',False),('/rtx/flow/rayTracedTranslucencyEnabled',True)]
    old_settings={k:settings.get(k) for k,v in changes};changed=[]
    try:
        if not Sdf.CopySpec(future.GetRootLayer(),Sdf.Path(FLOW),layer,Sdf.Path(FLOW)): raise RuntimeError('Could not copy the future Flow fog.')
        flow=stage.GetPrimAtPath(FLOW)
        for p in Usd.PrimRange(flow):
            a=p.GetAttribute('layer')
            if a and not a.Set(flow_layer): raise RuntimeError('Could not isolate the Flow simulation layer.')
        def shifted(v): return type(v)(v[0]+move[0],v[1]+move[1],v[2]+move[2])
        translation.Set(shifted(tv))
        for t,v in zip(samples,sample_values): translation.Set(shifted(v),Usd.TimeCode(t))
        scale.Set(type(sv)(*[v*1.15 for v in sv]))
        updated=bounds(bridge)
        if not city_box.GetMax()[0]<flow_x<updated.GetMin()[0]: raise RuntimeError('Bridge adjustment would move across the fog bank.')
        sidewalk=stage.GetPrimAtPath(SIDEWALK)
        if sidewalk:
            stage.Load(sidewalk.GetPath());sw=bounds(sidewalk)
            overlap_x=updated.GetMax()[0]>sw.GetMin()[0] and updated.GetMin()[0]<sw.GetMax()[0]
            overlap_z=updated.GetMax()[2]>sw.GetMin()[2] and updated.GetMin()[2]<sw.GetMax()[2]
            if overlap_x and overlap_z: raise RuntimeError('Enlarging the bridge would overlap the sidewalk; no changes made.')
        for key,value in changes: settings.set(key,value);changed.append(key)
        if old_mist: UsdGeom.Imageable(old_mist).MakeInvisible()
        print('Bridge moved 4 m left in the current view and enlarged by 15%.')
        print('Copied the future NVIDIA Flow simulation; previous flat mist is hidden.')
        print('Play the timeline and allow time for the live fog to build. Review before saving.')
    except Exception:
        stage.RemovePrim(FLOW);scale.Set(sv);translation.Set(tv)
        for t,v in zip(samples,sample_values):translation.Set(v,Usd.TimeCode(t))
        if old_mist: UsdGeom.Imageable(old_mist).GetVisibilityAttr().Set(old_vis or UsdGeom.Tokens.inherited)
        for key in reversed(changed):
            try:
                if old_settings[key] is None: settings.destroy_item(key)
                else: settings.set(key,old_settings[key])
            except Exception: pass
        raise

if __name__=='__main__':
    import carb.settings, omni.usd, omni.kit.app
    from omni.kit.viewport.utility import get_active_viewport
    manager=omni.kit.app.get_app().get_extension_manager()
    if not manager.is_extension_enabled('omni.flowusd'):
        if not manager.set_extension_enabled_immediate('omni.flowusd',True):
            raise RuntimeError('NVIDIA Flow could not be enabled; no scene changes were made.')
    viewport=get_active_viewport()
    path=viewport.camera_path if viewport else None
    run(omni.usd.get_context().get_stage(),carb.settings.get_settings(),path)
