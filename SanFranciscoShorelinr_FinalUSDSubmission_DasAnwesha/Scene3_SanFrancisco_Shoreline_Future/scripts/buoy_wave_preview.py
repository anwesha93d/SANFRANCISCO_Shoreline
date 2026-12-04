"""Add an illustrative wave-following bob to the previously simulated buoy.

The existing PhysX-baked mean-level track remains unchanged. The ocean shader
produces a normal effect rather than a displaced surface, so the additional
wave motion is an authored approximation, not measured wave physics.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom

BUOY=Sdf.Path('/SeaLevelBuoy_PhysX_Baked')
WAVE=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MARK='userProperties:illustrativeWaveBob20261123'

def _snapshot(stage):
    items=[]
    for path,name in ((str(BUOY),'xformOp:translate'),('/World/Water','xformOp:translate'),
      (str(WAVE),'inputs:level_progressive_v_motion'),('/World/Golden_Gate_Bridge_Connected','xformOp:translate'),
      ('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate')):
        p=stage.GetPrimAtPath(path);a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Missing buoy or waterfront animation: '+path+'.'+name)
        times=tuple(a.GetTimeSamples());items.append((str(a.GetPath()),a.Get(),times,tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),tuple(items))

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront stage first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Expected the 0–1240 waterfront animation at 60 fps.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage.')
    prim=stage.GetPrimAtPath(BUOY); waveprim=stage.GetPrimAtPath(WAVE)
    if not prim or not prim.IsA(UsdGeom.Xform) or not waveprim: raise RuntimeError('The existing buoy or water wave shader is missing.')
    if prim.GetAttribute(MARK): raise RuntimeError('The buoy wave preview is already installed.')
    xf=UsdGeom.Xformable(prim);ops=xf.GetOrderedXformOps()
    if [str(o.GetOpName()) for o in ops]!=['xformOp:translate']: raise RuntimeError('Buoy transforms differ from expected.')
    trans=ops[0].GetAttr();times=trans.GetTimeSamples()
    if times!=list(map(float,range(1241))): raise RuntimeError('The buoy does not have the expected baked animation.')
    for a in (trans,xf.GetXformOpOrderAttr()):
        for spec in a.GetPropertyStack():
            if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'): raise RuntimeError('A session override controls the buoy.')
    wave=waveprim.GetAttribute('inputs:level_progressive_v_motion')
    if not wave or wave.GetTimeSamples()!=[0.,1120.,1240.]: raise RuntimeError('The wave animation differs from expected.')
    wavevalues=[float(wave.Get(Usd.TimeCode(t))) for t in range(1241)]
    if any(not math.isfinite(x) for x in wavevalues) or wavevalues[-1]-wavevalues[0]<=0: raise RuntimeError('Cannot read the water-wave timing.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'buoy':prim,'wave':wavevalues,'snapshot':_snapshot(stage)}

def rollback(stage,plan):
    if plan['stage']!=stage or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Unable to restore scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or plan['buoy'].GetAttribute(MARK): raise RuntimeError('Buoy changed after preflight.')
    try:
        xf=UsdGeom.Xformable(plan['buoy'])
        bob=xf.AddTranslateOp(opSuffix='waveBob');tiltx=xf.AddRotateXOp(opSuffix='waveBob');tiltz=xf.AddRotateZOp(opSuffix='waveBob')
        vals=plan['wave'];start=vals[0];span=vals[-1]-start
        # Eight complete oscillations follow the shader's motion timing and
        # end at exactly the starting pose at the timeline loop.
        for t in range(0,1241,5):
            phase=2*math.pi*8*(vals[t]-start)/span
            if not bob.Set(Gf.Vec3d(0,7*math.sin(phase),0),Usd.TimeCode(t)): raise RuntimeError('Cannot animate buoy bob.')
            if not tiltx.Set(float(3.5*math.sin(phase)),Usd.TimeCode(t)): raise RuntimeError('Cannot animate buoy tilt.')
            if not tiltz.Set(float(2.0*math.sin(phase)),Usd.TimeCode(t)): raise RuntimeError('Cannot animate buoy tilt.')
        if not plan['buoy'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Cannot mark buoy wave preview.')
        if _snapshot(stage)!=plan['snapshot']: raise RuntimeError('Existing buoy or waterfront animation changed.')
        for attr in (bob.GetAttr(),tiltx.GetAttr(),tiltz.GetAttr()):
            a=attr.Get(0);b=attr.Get(1240)
            if (Gf.Vec3d(a)-Gf.Vec3d(b)).GetLength()>1e-5 if hasattr(a,'__len__') else abs(a-b)>1e-5:
                raise RuntimeError('Buoy wave motion does not loop.')
    except Exception:
        rollback(stage,plan);raise
    print('Added illustrative buoy bob and tilt timed to the water shader. Not a fluid or wave-interaction simulation.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
