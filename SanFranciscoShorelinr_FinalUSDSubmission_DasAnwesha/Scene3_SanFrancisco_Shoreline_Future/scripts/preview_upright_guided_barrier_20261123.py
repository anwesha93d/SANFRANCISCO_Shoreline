"""Replace the prior cartoon-water barrier with an upright, guided wall.

The upright wall follows a newly computed CPU PhysX buoyancy trajectory.
It reaches a vertical guide stop; the animated mean water can then cross its
crest. This preview edits the open stage but does not save it.
"""
import hashlib, importlib.util, json, math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

FOLDER=Path(__file__).resolve().parent
TRACE=FOLDER/'upright_barrier_physx_trace_20261123.json'
HASH='037c228bfec6b589a633d94821c6ff5c2ccc5eef60206e168a83a948c665fb36'
ROOT=Sdf.Path('/Guided_Floating_Flood_Barrier_20261123')
PANEL=ROOT.AppendChild('FloatingPanel')
HULL=PANEL.AppendChild('Hull')
STRIPE=PANEL.AppendChild('UpperStripe')
OLD_FX=PANEL.AppendChild('IllustrativeOvertopping_20261123')
WATER=Sdf.Path('/World/Water')
MARK='userProperties:uprightGuideStop20261123'
TIMES=(0,160,320,480,640,800,960,1120,1240)
RISES=(0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112)

def _helper():
    path=FOLDER/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('upright_barrier_guard',str(path))
    if not spec or not spec.loader:raise RuntimeError('Missing scene safety helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _read():
    if not TRACE.is_file():raise RuntimeError('Missing the verified upright barrier physics trajectory.')
    raw=TRACE.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if digest!=HASH:raise RuntimeError('The verified upright barrier physics trajectory has changed.')
    data=json.loads(raw);samples=data.get('samples_height_cm_relative_to_start',[])
    if data.get('fps')!=60 or data.get('water_keys_cm')!=[[t,r] for t,r in zip(TIMES,RISES)] or data.get('barrier_cm')!=[300.,180.,60.] or len(samples)!=1241:raise RuntimeError('The physics data does not match this waterfront timeline.')
    if any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in samples):raise RuntimeError('The physics trajectory contains invalid values.')
    if abs(samples[0])>.1 or abs(samples[-1]-20)>2 or max(samples)>22 or min(samples)<-2:raise RuntimeError('The vertical guide trajectory is outside its allowed range.')
    return data,samples,digest

def _single(prim,kind):
    if not prim:raise RuntimeError('A barrier component is missing.')
    ops=[x.GetAttr() for x in UsdGeom.Xformable(prim).GetOrderedXformOps() if x.GetOpType()==kind]
    if len(ops)!=1 or ops[0].Get() is None or ops[0].GetTimeSamples():raise RuntimeError('Unexpected barrier component transform: '+str(prim.GetPath()))
    return ops[0]

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter 0–1240 waterfront scene.')
    prim=stage.GetPrimAtPath(ROOT);panel=stage.GetPrimAtPath(PANEL)
    if not prim or not panel or 'PhysX' not in str(prim.GetCustomDataByKey('simulation') or ''):raise RuntimeError('The previous guided flood barrier is missing or unexpected.')
    if prim.GetAttribute(MARK):raise RuntimeError('The upright barrier preview is already applied.')
    ops=UsdGeom.Xformable(panel).GetOrderedXformOps()
    if len(ops)!=1 or ops[0].GetOpType()!=UsdGeom.XformOp.TypeTranslate:raise RuntimeError('Unexpected barrier motion transform.')
    motion=ops[0].GetAttr();times=motion.GetTimeSamples()
    if times!=list(map(float,range(1241))):raise RuntimeError('The previous barrier motion differs from expected.')
    old=motion.Get(Usd.TimeCode(0));
    if old is None:raise RuntimeError('Cannot read the barrier position.')
    parts=[]
    for path,kind in ((HULL,UsdGeom.XformOp.TypeScale),(STRIPE,UsdGeom.XformOp.TypeScale),(STRIPE,UsdGeom.XformOp.TypeTranslate)):
        attr=_single(stage.GetPrimAtPath(path),kind);parts.append(attr)
    guides=[]
    for i in (0,1):
        for name in ('GuidePost_%d'%i,'GuideCap_%d'%i):guides.append((i,_single(stage.GetPrimAtPath(ROOT.AppendChild(name)),UsdGeom.XformOp.TypeTranslate)))
    for attr in [motion]+parts+[a for _,a in guides]:
        if any(spec.layer==stage.GetSessionLayer() and (spec.HasInfo('default') or spec.HasInfo('timeSamples')) for spec in attr.GetPropertyStack()):raise RuntimeError('A session override controls '+str(attr.GetPath()))
    fx=stage.GetPrimAtPath(OLD_FX)
    if fx and any(spec.layer==stage.GetSessionLayer() for spec in fx.GetPrimStack()):raise RuntimeError('The old water effect has a session override; no changes made.')
    water=stage.GetPrimAtPath(WATER);wat=water.GetAttribute('xformOp:translate') if water else None
    if not wat or wat.GetTimeSamples()!=list(map(float,TIMES)):raise RuntimeError('The water animation differs from the verified simulation.')
    base=wat.Get(0)
    if any(abs(wat.Get(t)[1]-base[1]-r)>.002 for t,r in zip(TIMES,RISES)):raise RuntimeError('Water rise differs from the verified physics.')
    box=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    if box.IsEmpty():raise RuntimeError('Cannot measure the water.')
    y0=box.GetMax()[1];data,samples,digest=_read()
    if abs(old[1]-y0)>.05:raise RuntimeError('The existing barrier is not at the expected water level.')
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'prim':prim,'motion':motion,'old':old,'parts':parts,'guides':guides,'water_y':y0,'samples':samples,'data':data,'digest':digest,'helper':helper,'snapshot':helper._snapshot(stage),'old_fx':bool(fx)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore the prior scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or plan['prim'].GetAttribute(MARK):raise RuntimeError('The barrier changed after the check.')
    try:
        if plan['old_fx']:
            if not stage.RemovePrim(OLD_FX):raise RuntimeError('Could not remove the prior cartoon-water effect.')
            still=stage.GetPrimAtPath(OLD_FX)
            if still and not still.SetActive(False):raise RuntimeError('Could not hide the prior cartoon-water effect.')
            still=stage.GetPrimAtPath(OLD_FX)
            if still and still.IsActive():raise RuntimeError('The prior cartoon-water effect remains active.')
        hull,ss,st=plan['parts'];hs=hull.Get();oldss=ss.Get();oldst=st.Get()
        if not hull.Set(type(hs)(60,180,300)):raise RuntimeError('Cannot resize the upright wall.')
        if not ss.Set(type(oldss)(3,10,290)) or not st.Set(type(oldst)(31,78,0)):raise RuntimeError('Cannot align the wall stripe.')
        z=float(plan['old'][2])
        for i,a in plan['guides']:
            p=a.Get();new=type(p)(p[0],p[1],z+(-160 if i==0 else 160))
            if not a.Set(new):raise RuntimeError('Cannot align the vertical guides.')
        for t,h in enumerate(plan['samples']):
            if not plan['motion'].Set(type(plan['old'])(plan['old'][0],plan['water_y']+h,plan['old'][2]),Usd.TimeCode(t)):raise RuntimeError('Cannot write the verified guide trajectory.')
        metal=UsdShade.Material(stage.GetPrimAtPath(ROOT.AppendPath('Looks/GuideMetal')))
        if not metal:raise RuntimeError('Missing guide material.')
        for i,side in enumerate((-1,1)):
            path=PANEL.AppendChild('VerticalStile_%d'%i);c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1.)
            c.AddTranslateOp().Set(Gf.Vec3d(31.9,0,side*125));c.AddScaleOp().Set(Gf.Vec3f(3,172,5))
            if not UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(metal):raise RuntimeError('Cannot bind the upright wall detail.')
        plan['prim'].SetCustomDataByKey('simulation','Baked CPU PhysX buoyant upright rigid panel with Y-axis prismatic guide; upper stop at +20cm. Hydrostatic forcing is approximate, not a fluid simulation.')
        plan['prim'].SetCustomDataByKey('simulationSHA256',plan['digest'])
        if not plan['prim'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not mark the upright barrier preview.')
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('Existing waterfront animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    print('Replaced the old effect with a 3 m wide, 1.8 m tall guided wall. PhysX lift stops at +20 cm; mean water first exceeds the crest at frame %s. Scene not saved.'%plan['data']['first_overtop_frame'])

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
