"""Add illustrative fixed piers and moving sleeves under the concept bridge.

Imported by a coordinator; no side effects on import or automatic saving.
The original model, bridge animation and water are not edited. This is a
visual concept, not engineering, bathymetry, or physics validation.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

BRIDGE = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
FIXED = Sdf.Path('/Concept_GoldenGate_LeverLift/BridgeGrounding')
MOVING = BRIDGE.AppendChild('BridgeGroundingSleeves')
WATER = Sdf.Path('/World/Water')
TIMES = [float(i) for i in range(0, 1401, 200)] + [1520.0]
RISE = [0., 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112, 134.112]
POSITIONS = (-1170.0, -640.0, 640.0, 1170.0)

def preflight(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Set the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01) > 1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60.) > 1e-8 or abs(stage.GetEndTimeCode()-1520.) > 1e-8:
        raise RuntimeError('Expected the 0–1520 forward water animation.')
    bridge = stage.GetPrimAtPath(BRIDGE)
    water = stage.GetPrimAtPath(WATER)
    concept = stage.GetPrimAtPath('/Concept_GoldenGate_LeverLift')
    road = stage.GetPrimAtPath(BRIDGE.AppendChild('road'))
    if not bridge or not bridge.IsLoaded() or not water or not concept or not road:
        raise RuntimeError('Expected loaded animated bridge, road, water and lever mechanism.')
    if bridge.IsInstanceable() or bridge.IsInstanceProxy():
        raise RuntimeError('Bridge is instanced; cannot add sleeves safely.')
    if stage.GetPrimAtPath(FIXED) or stage.GetPrimAtPath(MOVING):
        raise RuntimeError('Bridge supports already exist; no changes made.')
    bt=bridge.GetAttribute('xformOp:translate'); wt=water.GetAttribute('xformOp:translate')
    if not bt or not wt or bt.GetTimeSamples()!=TIMES or wt.GetTimeSamples()!=TIMES:
        raise RuntimeError('Expected nine bridge and water animation samples.')
    b0=bt.Get(0); w0=wt.Get(0)
    if b0 is None or w0 is None:
        raise RuntimeError('Cannot read starting positions.')
    matrices=[]
    for time,rise in zip(TIMES,RISE):
        b=bt.Get(time); w=wt.Get(time)
        if b is None or w is None or abs(b[1]-b0[1]-rise)>.001 or abs(w[1]-w0[1]-rise)>.001 or any(abs(b[j]-b0[j])>1e-5 or abs(w[j]-w0[j])>1e-5 for j in (0,2)):
            raise RuntimeError('Bridge/water height differs at frame %s.' % time)
        matrices.append(UsdGeom.XformCache(Usd.TimeCode(time)).GetLocalToWorldTransform(bridge))
    for i in range(1,len(matrices)):
        if any(abs(matrices[i][r][c]-matrices[0][r][c])>1e-6 for r in range(3) for c in range(3)):
            raise RuntimeError('Bridge orientation or scale changes over time.')
        delta=matrices[i].ExtractTranslation()-matrices[0].ExtractTranslation()
        if abs(delta[0])>.001 or abs(delta[2])>.001 or abs(delta[1]-RISE[i])>.001:
            raise RuntimeError('Bridge world motion differs from the water level.')
    m=matrices[0]
    if (m.TransformDir(Gf.Vec3d(0,0,1))-Gf.Vec3d(0,2,0)).GetLength()>.001:
        raise RuntimeError('Bridge source-axis conversion differs from expected.')
    concept_world=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(concept)
    if any(abs(concept_world[r][c]-(1.0 if r==c else 0.0))>1e-6 for r in range(4) for c in range(4)):
        raise RuntimeError('Lever group has an unexpected transform.')
    for time in TIMES:
        current=UsdGeom.XformCache(Usd.TimeCode(time)).GetLocalToWorldTransform(concept)
        if any(abs(current[r][c]-concept_world[r][c])>1e-6 for r in range(4) for c in range(4)):
            raise RuntimeError('Lever support group moves over time.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False)
    bounds=cache.ComputeRelativeBound(road,bridge).ComputeAlignedRange()
    if bounds.IsEmpty():
        raise RuntimeError('Cannot measure bridge roadway.')
    lo,hi=bounds.GetMin(),bounds.GetMax()
    if abs(lo[0]+1170)>.1 or abs(hi[0]-1170)>.1 or not 60.<lo[2]<70.:
        raise RuntimeError('Bridge roadway dimensions differ.')
    attachment_z=float(lo[2])
    attachments=[m.Transform(Gf.Vec3d(x,0,attachment_z)) for x in POSITIONS]
    top=attachments[0][1]-20.0
    bottom=-250.0
    if top <= 0 or top-bottom < 100.0:
        raise RuntimeError('Bridge foundation height differs from expected.')
    # Cylinders at tower centres must stay clear of the lever support posts.
    for name,point in [('TowerLever_01',attachments[1]),('TowerLever_02',attachments[2])]:
        p=stage.GetPrimAtPath('/Concept_GoldenGate_LeverLift/'+name+'/FixedSupport')
        if not p:
            raise RuntimeError('Expected lever support missing: '+name)
        box=cache.ComputeWorldBound(p).ComputeAlignedRange()
        if box.IsEmpty(): raise RuntimeError('Cannot measure lever support: '+name)
        if (box.GetMin()[0]-42 <= point[0] <= box.GetMax()[0]+42 and box.GetMin()[2]-42 <= point[2] <= box.GetMax()[2]+42):
            raise RuntimeError('Bridge pier would intersect lever support: '+name)
    # Moving sleeve extends 200 cm below the road and should still overlap the
    # fixed pier at the largest 134.112 cm rise.
    if top-(attachments[0][1]+RISE[-1]-200.0) < 20.0:
        raise RuntimeError('Telescoping overlap is insufficient.')
    return {'stage':stage,'bridge':bridge,'water':water,'road':road,'matrices':matrices,
            'attachment_z':attachment_z,'attachments':attachments,'top':top,'bottom':bottom,'applied':False}

def _material(stage,path,color,metal,rough):
    mat=UsdShade.Material.Define(stage,path)
    shader=UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat

def _bind(prim,mat):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)

def rollback(stage,plan):
    if plan.get('stage') != stage:
        raise RuntimeError('Invalid bridge support plan.')
    for path in (MOVING,FIXED):
        if stage.GetPrimAtPath(path): stage.RemovePrim(path)
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied'):
        raise RuntimeError('Invalid or already applied bridge support plan.')
    try:
        fixed=UsdGeom.Xform.Define(stage,FIXED)
        fixed.GetPrim().SetCustomDataByKey('description','Illustrative foundations and sleeves; no seabed, structural or physics validation.')
        concrete=_material(stage,FIXED.AppendPath('Looks/Concrete'),(.29,.32,.33),.08,.8)
        steel=_material(stage,FIXED.AppendPath('Looks/Steel'),(.43,.50,.53),.65,.3)
        UsdGeom.Xform.Define(stage,MOVING)
        for i,(x,point) in enumerate(zip(POSITIONS,plan['attachments']),1):
            pier=UsdGeom.Cylinder.Define(stage,FIXED.AppendChild('FixedPier_%02d'%i))
            pier.CreateAxisAttr(UsdGeom.Tokens.y); pier.CreateRadiusAttr(42.)
            pier.CreateHeightAttr(plan['top']-plan['bottom'])
            pier.AddTranslateOp().Set(Gf.Vec3d(point[0],(plan['top']+plan['bottom'])/2,point[2]))
            _bind(pier.GetPrim(),concrete)
            foot=UsdGeom.Cylinder.Define(stage,FIXED.AppendChild('UnderwaterFooting_%02d'%i))
            foot.CreateAxisAttr(UsdGeom.Tokens.y);foot.CreateRadiusAttr(65.);foot.CreateHeightAttr(25.)
            foot.AddTranslateOp().Set(Gf.Vec3d(point[0],plan['bottom'],point[2]));_bind(foot.GetPrim(),concrete)
            sleeve=UsdGeom.Cylinder.Define(stage,MOVING.AppendChild('RisingSleeve_%02d'%i))
            sleeve.CreateAxisAttr(UsdGeom.Tokens.z);sleeve.CreateRadiusAttr(15.);sleeve.CreateHeightAttr(100.)
            sleeve.AddTranslateOp().Set(Gf.Vec3d(x,0,plan['attachment_z']-50.));_bind(sleeve.GetPrim(),steel)
        # Verify endpoints remain fixed/moving and retain overlap with the pier.
        for t in (0,660,1400,1520):
            cache=UsdGeom.XformCache(Usd.TimeCode(t)); m=cache.GetLocalToWorldTransform(plan['bridge'])
            for i,x in enumerate(POSITIONS,1):
                sleeve=stage.GetPrimAtPath(MOVING.AppendChild('RisingSleeve_%02d'%i))
                mat=cache.GetLocalToWorldTransform(sleeve)
                top=mat.Transform(Gf.Vec3d(0,0,50.));bottom=mat.Transform(Gf.Vec3d(0,0,-50.))
                expected=m.Transform(Gf.Vec3d(x,0,plan['attachment_z']))
                if (top-expected).GetLength()>.001 or plan['top']-bottom[1] < 20.0:
                    raise RuntimeError('Bridge support alignment failed at frame %s.'%t)
        plan['applied']=True
    except Exception:
        rollback(stage,plan)
        raise
    print('Added four fixed bridge foundations and telescoping sleeves.')
    print('Sleeves move with the bridge; foundations and existing lever mechanism stay fixed.')
    print('Illustrative supports only; seabed contact and structural engineering are not verified.')
