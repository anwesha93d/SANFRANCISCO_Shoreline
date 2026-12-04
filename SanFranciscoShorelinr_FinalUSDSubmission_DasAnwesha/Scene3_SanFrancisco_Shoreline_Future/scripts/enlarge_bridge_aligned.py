"""Enlarge the concept bridge while retaining its animated lift and supports.

Only the bridge scale and companion support placement are updated; bridge,
water, deck, and lever animation samples remain exactly as authored. This is
an illustrative visual model, not a structural engineering simulation.
"""
from pxr import Gf, Sdf, Usd, UsdGeom

BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
CONCEPT=Sdf.Path('/Concept_GoldenGate_LeverLift')
WATER=Sdf.Path('/World/Water')
GUIDE=CONCEPT.AppendChild('ActualBridgeRiseGuide')
MARKER=BRIDGE.AppendChild('ActualBridgeRiseMarker')
MARK='userProperties:enlargedBridge20261122'
FACTOR=1.25
TIMES=[0.,160.,320.,480.,640.,800.,960.,1120.,1240.]
POSITIONS=(-1170.,-640.,640.,1170.)

def _static(stage,prim,name):
    a=prim.GetAttribute(name) if prim else None
    if not a or a.GetTimeSamples() or a.Get() is None:
        raise RuntimeError('Expected a static bridge support attribute: '+str(prim.GetPath())+'.'+name if prim else 'Bridge support is missing.')
    for spec in a.GetPropertyStack():
        if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'):
            raise RuntimeError('A session layer overrides '+str(a.GetPath()))
    return a

def _world(stage,path,t):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Missing bridge component: '+str(path))
    return UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p)

def _snapshot(stage):
    paths=[(WATER,'xformOp:translate'),(BRIDGE,'xformOp:translate'),
           (Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck'),'xformOp:translate')]
    for i in (1,2):
        p=CONCEPT.AppendPath('TowerLever_%02d'%i)
        paths.extend([(p.AppendChild('LeverBeam'),'xformOp:rotateX'),(p.AppendChild('BridgeAttachment'),'xformOp:translate')])
    out=[]
    for path,name in paths:
        p=stage.GetPrimAtPath(path);a=p.GetAttribute(name) if p else None
        if not a:raise RuntimeError('Expected animation is missing: '+str(path)+'.'+name)
        ts=a.GetTimeSamples();out.append((str(a.GetPath()),tuple(ts),tuple(a.Get(Usd.TimeCode(t)) for t in ts)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),out)

def preflight(stage):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer()!=root:
        raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):
        raise RuntimeError('Expected the 0–1240 waterfront timeline at 60 fps.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront stage.')
    bridge=stage.GetPrimAtPath(BRIDGE);water=stage.GetPrimAtPath(WATER);concept=stage.GetPrimAtPath(CONCEPT)
    if not bridge or not bridge.IsLoaded() or not water or not concept or stage.GetPrimAtPath(BRIDGE).GetAttribute(MARK):
        raise RuntimeError('Bridge, water or mechanism is missing, or enlargement is already installed.')
    if bridge.IsInstanceable() or bridge.IsInstanceProxy():raise RuntimeError('The bridge is instanced.')
    scale=_static(stage,bridge,'xformOp:scale');old=scale.Get()
    if any(abs(float(v)-.02)>1e-6 for v in old):raise RuntimeError('Bridge size differs from the expected setup.')
    stack=scale.GetPropertyStack()
    if not stack or stack[0].layer!=root:
        raise RuntimeError('A stronger layer controls bridge size.')
    bt=bridge.GetAttribute('xformOp:translate');wt=water.GetAttribute('xformOp:translate')
    if not bt or not wt or bt.GetTimeSamples()!=TIMES or wt.GetTimeSamples()!=TIMES:
        raise RuntimeError('Expected bridge/water movement is missing.')
    b0=bt.Get(0);w0=wt.Get(0)
    for t in TIMES:
        b=bt.Get(t);w=wt.Get(t)
        if abs((b[1]-b0[1])-(w[1]-w0[1]))>.001:
            raise RuntimeError('Bridge does not track the water at frame '+str(t))
    cm=_world(stage,CONCEPT,0)
    if any(abs(cm[i][j]-(1. if i==j else 0.))>1e-6 for i in range(4) for j in range(4)):
        raise RuntimeError('The bridge mechanism has an unexpected parent transform.')
    lever=[]
    for i in (1,2):
        parent=stage.GetPrimAtPath(CONCEPT.AppendChild('TowerLever_%02d'%i))
        support=stage.GetPrimAtPath(parent.GetPath().AppendChild('FixedSupport')) if parent else None
        foot=stage.GetPrimAtPath(parent.GetPath().AppendChild('SupportFoot')) if parent else None
        a=_static(stage,parent,'xformOp:translate');sa=_static(stage,support,'xformOp:translate')
        sh=_static(stage,support,'height');fa=_static(stage,foot,'xformOp:translate')
        if abs(float(sh.Get())-450.)>.01:raise RuntimeError('Lever support dimensions differ.')
        lever.append((a,sa,sh,fa))
    piers=[]
    for i in range(1,5):
        p=stage.GetPrimAtPath(CONCEPT.AppendPath('BridgeGrounding/FixedPier_%02d'%i))
        f=stage.GetPrimAtPath(CONCEPT.AppendPath('BridgeGrounding/UnderwaterFooting_%02d'%i))
        sleeve=stage.GetPrimAtPath(BRIDGE.AppendPath('BridgeGroundingSleeves/RisingSleeve_%02d'%i))
        if not sleeve:raise RuntimeError('Expected moving bridge sleeve is missing.')
        piers.append((_static(stage,p,'xformOp:translate'),_static(stage,p,'height'),_static(stage,f,'xformOp:translate'),sleeve))
    guide=stage.GetPrimAtPath(GUIDE);marker=stage.GetPrimAtPath(MARKER)
    gp=_static(stage,guide,'xformOp:translate')
    post=stage.GetPrimAtPath(GUIDE.AppendChild('Post'))
    posttr=_static(stage,post,'xformOp:translate');postscale=_static(stage,post,'xformOp:scale')
    if not marker:raise RuntimeError('Bridge rise marker is missing.')
    before=_world(stage,BRIDGE,0);origin=before.ExtractTranslation()
    markerpos=_world(stage,MARKER,0).ExtractTranslation()
    levers=[]
    for i,x in enumerate((-640.,640.),1):
        p=CONCEPT.AppendPath('TowerLever_%02d/BridgeAttachment'%i)
        off=[]
        for t in (0,640,1120,1240):
            anchor=_world(stage,BRIDGE,t).Transform(Gf.Vec3d(x,0,175))
            off.append(_world(stage,p,t).ExtractTranslation()-anchor)
        levers.append(off)
    return {'stage':stage,'root':root,'before':root.ExportToString(),'bridge':bridge,'scale':scale,'old':old,
            'lever':lever,'piers':piers,'guide':(gp,posttr,postscale),'world':before,'origin':origin,
            'markerpos':markerpos,'offsets':levers,'snapshot':_snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the original stage. Do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or plan['bridge'].GetAttribute(MARK):raise RuntimeError('Bridge changed after the check.')
    try:
        scale=plan['old']
        if not plan['scale'].Set(type(scale)(*(float(x)*FACTOR for x in scale))):
            raise RuntimeError('Could not enlarge the bridge.')
        if any(abs(float(v)-float(scale[i])*FACTOR)>1e-6 for i,v in enumerate(plan['scale'].Get())):
            raise RuntimeError('The bridge size did not compose as expected.')
        new=_world(stage,BRIDGE,0);old=plan['world']
        def delta(p):return new.Transform(p)-old.Transform(p)
        for j,(a,sa,sh,fa) in enumerate(plan['lever']):
            x=(-640.,640.)[j];d=delta(Gf.Vec3d(x,0,175));base=a.Get();a.Set(type(base)(*(base[i]+d[i] for i in range(3))))
            h=float(sh.Get());sh.Set(h+d[1]);sv=sa.Get();sa.Set(type(sv)(sv[0],sv[1]-d[1]/2,sv[2]))
            fv=fa.Get();fa.Set(type(fv)(fv[0],fv[1]-d[1],fv[2]))
        for j,(a,h,foot,sleeve) in enumerate(plan['piers']):
            d=delta(Gf.Vec3d(POSITIONS[j],0,65.3));v=a.Get();f=foot.Get()
            a.Set(type(v)(v[0]+d[0],v[1]+d[1]/2,v[2]+d[2]));h.Set(float(h.Get())+d[1])
            foot.Set(type(f)(f[0]+d[0],f[1],f[2]+d[2]))
        gp,posttr,postscale=plan['guide']
        d=_world(stage,MARKER,0).ExtractTranslation()-plan['markerpos'];v=gp.Get();gp.Set(type(v)(*(v[i]+d[i] for i in range(3))))
        v=posttr.Get();posttr.Set(type(v)(v[0],v[1]-d[1]/2,v[2]));v=postscale.Get();postscale.Set(type(v)(v[0],v[1]+d[1],v[2]))
        for i,x in enumerate((-640.,640.),1):
            p=CONCEPT.AppendPath('TowerLever_%02d/BridgeAttachment'%i)
            for j,t in enumerate((0,640,1120,1240)):
                anchor=_world(stage,BRIDGE,t).Transform(Gf.Vec3d(x,0,175))
                actual=_world(stage,p,t).ExtractTranslation()-anchor
                if (actual-plan['offsets'][i-1][j]).GetLength()>.005:
                    raise RuntimeError('Lever connection changed at frame '+str(t))
        for j,(a,h,foot,sleeve) in enumerate(plan['piers']):
            for t in (0,1120,1240):
                m=_world(stage,sleeve.GetPath(),t);top=m.Transform(Gf.Vec3d(0,0,50));bottom=m.Transform(Gf.Vec3d(0,0,-50))
                target=_world(stage,BRIDGE,t).Transform(Gf.Vec3d(POSITIONS[j],0,65.3));fixed=a.Get();pier_top=fixed[1]+h.Get()/2
                if (top-target).GetLength()>.05 or abs(top[0]-fixed[0])>.05 or abs(top[2]-fixed[2])>.05 or pier_top-bottom[1]<20:
                    raise RuntimeError('Bridge pier or sleeve is not aligned at frame '+str(t))
        if _snapshot(stage)!=plan['snapshot']:raise RuntimeError('An existing animation or timeline changed unexpectedly.')
        if not plan['bridge'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not mark bridge update.')
    except Exception:
        rollback(stage,plan);raise
    print('Bridge enlarged 25%; levers, piers, marker and guide aligned. Waterfront and animation unchanged.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
