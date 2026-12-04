"""Make the existing skyline a quieter background, keeping its ground aligned.

Applies a vertical affine correction to the city and matching foundations;
water, bridge, promenade and their animation are not edited. No stage is saved.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

COAST=Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront')
CITY=COAST.AppendChild('CityPlacement')
GROUND=COAST.AppendChild('CityGrounding')
LAND=COAST.AppendChild('CoastalLand')
MARK='userProperties:skylineBalanced20261122'
FACTOR=.82
OP='skylineBalance'

def _snapshot(stage):
    items=[]
    for path,name in (('/World/Water','xformOp:translate'),('/World/Golden_Gate_Bridge_Connected','xformOp:translate'),('/World/Waterfront_Reference_Models/MOVING_overlook_deck','xformOp:translate'),('/SeaLevelDisplay_Installed','xformOp:translate:displayPlacement')):
        p=stage.GetPrimAtPath(path);a=p.GetAttribute(name) if p else None
        if not a: raise RuntimeError('Missing scene animation: '+path)
        t=tuple(a.GetTimeSamples());items.append((path,name,a.Get(),t,tuple(a.Get(Usd.TimeCode(x)) for x in t)))
    for path,name in (('/SeaLevelBuoy_PhysX_Baked','xformOp:translate'),('/Concept_GoldenGate_LeverLift/TowerLever_01/LeverBeam','xformOp:rotateX'),('/Concept_GoldenGate_LeverLift/TowerLever_02/LeverBeam','xformOp:rotateX')):
        p=stage.GetPrimAtPath(path)
        if not p: continue
        a=p.GetAttribute(name)
        if not a: raise RuntimeError('Missing existing animation: '+path+'.'+name)
        t=tuple(a.GetTimeSamples());items.append((path,name,a.Get(),t,tuple(a.Get(Usd.TimeCode(x)) for x in t)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),items)

def _bbox(p):
    b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(p.GetPath()))
    return b

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage.')
    coast=stage.GetPrimAtPath(COAST);city=stage.GetPrimAtPath(CITY);ground=stage.GetPrimAtPath(GROUND);land=stage.GetPrimAtPath(LAND)
    if not all((coast,city,ground,land)): raise RuntimeError('The grounded skyline is missing.')
    if coast.GetAttribute(MARK): raise RuntimeError('This skyline adjustment is already installed.')
    names=['CityTerrain']+['Foundation_%02d'%i for i in range(5)]
    prims=[city]+[stage.GetPrimAtPath(GROUND.AppendChild(n)) for n in names]
    if not all(prims): raise RuntimeError('The expected city foundations are incomplete.')
    b=_bbox(land);base=float(b.GetMax()[1]);cache=UsdGeom.XformCache(0)
    data=[]
    for p in prims:
        xf=UsdGeom.Xformable(p)
        if not xf or xf.GetResetXformStack(): raise RuntimeError('Unexpected city transform: '+str(p.GetPath()))
        ops=xf.GetOrderedXformOps()
        if p.GetAttribute('xformOp:transform:'+OP) or any(o.GetAttr().GetTimeSamples() for o in ops): raise RuntimeError('City geometry has an existing or animated adjustment: '+str(p.GetPath()))
        for a in [xf.GetXformOpOrderAttr()]+[o.GetAttr() for o in ops]:
            for spec in a.GetPropertyStack():
                if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'): raise RuntimeError('A session override controls '+str(a.GetPath()))
        parent=cache.GetLocalToWorldTransform(p.GetParent())
        if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('City parent is not invertible.')
        # Parent space may rotate/scale horizontally, but must have world Y up.
        v=parent.TransformDir(Gf.Vec3d(0,1,0))
        if abs(v[0])>1e-6 or abs(v[2])>1e-6 or v[1]<=0: raise RuntimeError('Unexpected city orientation.')
        pivot=parent.GetInverse().Transform(Gf.Vec3d(0,base,0))[1]
        matrix=Gf.Matrix4d(1);matrix.SetScale(Gf.Vec3d(1,FACTOR,1));matrix.SetTranslateOnly(Gf.Vec3d(0,pivot*(1-FACTOR),0))
        world=cache.GetLocalToWorldTransform(p)
        data.append((p,tuple(ops),matrix,world))
    shaders=[]
    for path in [CITY.AppendPath('City/Mat_'+n+'/Surface') for n in ('stone','sandstone','warm_gray','brick','glass_wall','window')]+[GROUND.AppendPath('Looks/Facade_%02d/Surface'%i) for i in range(5)]:
        p=stage.GetPrimAtPath(path);a=p.GetAttribute('inputs:diffuseColor') if p else None
        if not a or a.GetTimeSamples() or a.GetConnections() or a.Get() is None: raise RuntimeError('Unexpected skyline material: '+str(path))
        for spec in a.GetPropertyStack():
            if spec.layer==stage.GetSessionLayer() and spec.HasInfo('default'): raise RuntimeError('A session override controls '+str(a.GetPath()))
        c=a.Get(); # Gently shift toward a neutral blue-gray; preserve relative color differences.
        new=Gf.Vec3f(*(0.78*float(c[i])+0.22*(.38,.42,.45)[i] for i in range(3)))
        shaders.append((a,new))
    return {'stage':stage,'root':root,'before':root.ExportToString(),'coast':coast,'prims':data,'shaders':shaders,'base':base,'snapshot':_snapshot(stage),'apron':cache.GetLocalToWorldTransform(stage.GetPrimAtPath(GROUND.AppendChild('LowShoreApron'))),'land':cache.GetLocalToWorldTransform(land)}

def apply(stage,plan):
    if stage!=plan['stage'] or plan['coast'].GetAttribute(MARK): raise RuntimeError('Skyline changed after preflight.')
    try:
        for p,old,matrix,before in plan['prims']:
            xf=UsdGeom.Xformable(p);op=xf.AddTransformOp(opSuffix=OP)
            if not op.Set(matrix) or not xf.SetXformOpOrder([op]+list(old)): raise RuntimeError('Cannot rebalance '+str(p.GetPath()))
        for a,v in plan['shaders']:
            if not a.Set(v): raise RuntimeError('Cannot soften '+str(a.GetPath()))
        cache=UsdGeom.XformCache(0)
        for p,old,matrix,before in plan['prims']:
            after=cache.GetLocalToWorldTransform(p)
            for point in (Gf.Vec3d(0,0,0),Gf.Vec3d(100,100,100)):
                q=before.Transform(point);r=after.Transform(point)
                if abs(r[0]-q[0])>.002 or abs(r[2]-q[2])>.002 or abs(r[1]-(plan['base']+(q[1]-plan['base'])*FACTOR))>.002:
                    raise RuntimeError('City and foundations do not align: '+str(p.GetPath()))
        if cache.GetLocalToWorldTransform(stage.GetPrimAtPath(GROUND.AppendChild('LowShoreApron')))!=plan['apron'] or cache.GetLocalToWorldTransform(stage.GetPrimAtPath(LAND))!=plan['land']:
            raise RuntimeError('The shoreline changed unexpectedly.')
        if _snapshot(stage)!=plan['snapshot']: raise RuntimeError('Waterfront animation or placement changed unexpectedly.')
        if not plan['coast'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Cannot record city adjustment.')
    except Exception as error:
        if not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']: raise RuntimeError('Restoration failed. Do not save the scene.') from error
        raise RuntimeError('No changes kept; previous scene restored. '+str(error)) from error
    print('Skyline height reduced 18%, city colors softened, and foundations kept aligned. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    stage=omni.usd.get_context().get_stage();apply(stage,preflight(stage))
