"""Illustrative Golden Gate bridge counterweight levers, following sea level.

This is an invented visual design; the real Golden Gate Bridge is fixed.
It is not a structural design, a buoyancy model, or a physics simulation.
Run in the open working scene; the script never saves the stage.
"""
import math
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first; no changes made.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Set the editable root layer; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
    raise RuntimeError('Expected a Y-up scene in centimeters; no changes made.')
if abs(stage.GetTimeCodesPerSecond()-60.) > 1e-8 or abs(stage.GetEndTimeCode()-1520.) > 1e-8 or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:
    raise RuntimeError('Expected the forward-only 0–1520 timeline; no changes made.')
bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
water=stage.GetPrimAtPath('/World/Water')
path=Sdf.Path('/Concept_GoldenGate_LeverLift')
if not bridge or not bridge.IsLoaded() or not water or stage.GetPrimAtPath(path):
    raise RuntimeError('Bridge or water missing, or this concept was already installed; no changes made.')
payload=bridge.GetMetadata('payload')
items=list(payload.GetAppliedItems()) if payload else []
if len(items)!=1 or not items[0].assetPath.replace('\\','/').endswith('/Golden_Gate_Bridge_Connected.usda'):
    raise RuntimeError('Unexpected bridge asset; no changes made.')
bridge_tr=bridge.GetAttribute('xformOp:translate')
water_tr=water.GetAttribute('xformOp:translate')
times=[float(t) for t in range(0,1401,200)]+[1520.0]
if not bridge_tr or bridge_tr.GetTimeSamples() or not water_tr or water_tr.GetTimeSamples()!=times:
    raise RuntimeError('Existing bridge or water animation differs; no changes made.')
if not bridge_tr.GetPropertyStack() or bridge_tr.GetPropertyStack()[0].layer!=root:
    raise RuntimeError('A stronger layer controls the bridge position; no changes made.')
if any(op.GetAttr().GetTimeSamples() for op in UsdGeom.Xformable(bridge).GetOrderedXformOps()):
    raise RuntimeError('Bridge already has an animated transform; no changes made.')
base=bridge_tr.Get(Usd.TimeCode(0))
water_start=water_tr.Get(Usd.TimeCode(0))
expected=[0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]
if base is None or water_start is None:
    raise RuntimeError('Starting positions unavailable; no changes made.')
for t,want in zip(times,expected):
    value=water_tr.Get(Usd.TimeCode(t))
    if value is None or abs(value[1]-water_start[1]-want)>.001 or abs(value[0]-water_start[0])>1e-5 or abs(value[2]-water_start[2])>1e-5:
        raise RuntimeError('Water animation differs at frame %s; no changes made.' % t)
cache0=UsdGeom.XformCache(Usd.TimeCode(0))
bridge_world=cache0.GetLocalToWorldTransform(bridge)
parent_world=cache0.GetLocalToWorldTransform(bridge.GetParent())
water_parent=cache0.GetLocalToWorldTransform(water.GetParent())
if any(abs(parent_world[i][j]-(1. if i==j else 0.))>1e-6 for i in range(3) for j in range(3)):
    raise RuntimeError('Bridge parent rotation or scale differs; no changes made.')
for t in times:
    cache=UsdGeom.XformCache(Usd.TimeCode(t))
    for a,b in ((cache.GetLocalToWorldTransform(bridge.GetParent()),parent_world),(cache.GetLocalToWorldTransform(water.GetParent()),water_parent)):
        if any(abs(a[i][j]-b[i][j])>1e-6 for i in range(4) for j in range(4)):
            raise RuntimeError('A parent transform changes over time; no changes made.')
    if (water_parent.TransformDir(Gf.Vec3d(0,1,0))-Gf.Vec3d(0,1,0)).GetLength()>1e-6:
        raise RuntimeError('Water up direction differs from world up; no changes made.')
tower0=bridge_world.Transform(Gf.Vec3d(-640,0,0))
tower1=bridge_world.Transform(Gf.Vec3d(640,0,0))
axis=Gf.Vec3d(tower1-tower0);axis[1]=0
if not 2500.<axis.GetLength()<2650.:
    raise RuntimeError('Bridge tower spacing differs from expected model; no changes made.')
axis.Normalize()
side=Gf.Cross(Gf.Vec3d(0,1,0),axis);side.Normalize()
yaw=math.degrees(math.atan2(axis[0],axis[2]))
L=220.0
samples=[float(t) for t in range(0,1401,20)]+[1520.0]
bridge_keys=[]

def make_material(name, color, metallic, roughness):
    material=UsdShade.Material.Define(stage,path.AppendPath('Looks/'+name))
    shader=UsdShade.Shader.Define(stage,material.GetPath().AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metallic)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(roughness)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return material

def bind(prim,material):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material)

def box(parent,name,position,size,material):
    p=UsdGeom.Cube.Define(stage,parent.AppendChild(name))
    p.CreateSizeAttr(1.0)
    tr=p.AddTranslateOp()
    tr.Set(Gf.Vec3d(*position))
    sc=p.AddScaleOp()
    sc.Set(Gf.Vec3f(*size))
    bind(p.GetPrim(),material)
    return p,tr,sc

def ball(parent,name,position,radius,material):
    p=UsdGeom.Sphere.Define(stage,parent.AppendChild(name))
    p.CreateRadiusAttr(radius)
    tr=p.AddTranslateOp()
    tr.Set(Gf.Vec3d(*position))
    bind(p.GetPrim(),material)
    return p,tr

try:
    concept=UsdGeom.Xform.Define(stage,path)
    concept.GetPrim().SetCustomDataByKey('description','Conceptual counterweight levers; fictional visual demonstration, not engineering or physics.')
    dark=make_material('StructuralMetal',(.11,.16,.19),.65,.38)
    light=make_material('BrightSteel',(.55,.63,.67),.75,.30)
    warning=make_material('SafetyOrange',(.82,.25,.08),.35,.38)
    for index,tower in enumerate((tower0,tower1),1):
        pivot=tower+Gf.Vec3d(0,350,0)-axis*L+side*80.
        ap=path.AppendChild('TowerLever_%02d' % index)
        assembly=UsdGeom.Xform.Define(stage,ap)
        assembly.AddTranslateOp().Set(pivot)
        assembly.AddRotateYOp().Set(yaw)
        post=UsdGeom.Cylinder.Define(stage,ap.AppendChild('FixedSupport'))
        post.CreateAxisAttr(UsdGeom.Tokens.y);post.CreateRadiusAttr(16.0);post.CreateHeightAttr(450.0)
        post.AddTranslateOp().Set(Gf.Vec3d(0,-225,0))
        bind(post.GetPrim(),dark)
        box(ap,'SupportFoot',(0,-445,0),(85,18,85),dark)
        ball(ap,'FixedPivot',(0,0,0),25.,light)
        boom=UsdGeom.Cube.Define(stage,ap.AppendChild('LeverBeam'))
        boom.CreateSizeAttr(1.0)
        rot=boom.AddRotateXOp();rot.Set(0.)
        boom.AddScaleOp().Set(Gf.Vec3f(24,16,L*2))
        bind(boom.GetPrim(),light)
        load,load_tr=ball(ap,'LoadJoint',(0,0,L),17.,warning)
        weight,weight_tr,_=box(ap,'Counterweight',(0,0,-L),(65,45,65),dark)
        slide,slide_tr,slide_sc=box(ap,'SlidingLink',(0,0,L),(22,14,.1),light)
        cross,cross_tr,_=box(ap,'BridgeAttachment',(-40,0,L),(80,18,24),warning)
        for t in samples:
            value=water_tr.Get(Usd.TimeCode(t))
            rise=float(value[1]-water_start[1])
            if not -1e-6<=rise<L:
                raise RuntimeError('Water rise is outside the lever range.')
            angle=-math.degrees(math.asin(rise/L))
            z=math.sqrt(L*L-rise*rise)
            rot.Set(angle,Usd.TimeCode(t))
            load_tr.Set(Gf.Vec3d(0,rise,z),Usd.TimeCode(t))
            weight_tr.Set(Gf.Vec3d(0,-rise,-z),Usd.TimeCode(t))
            slide_tr.Set(Gf.Vec3d(0,rise,(z+L)/2),Usd.TimeCode(t))
            slide_sc.Set(Gf.Vec3f(22,14,max(.1,L-z)),Usd.TimeCode(t))
            cross_tr.Set(Gf.Vec3d(-40,rise,L),Usd.TimeCode(t))
    for t in times:
        value=water_tr.Get(Usd.TimeCode(t))
        rise=value[1]-water_start[1]
        if not bridge_tr.Set(type(base)(base[0],base[1]+rise,base[2]),Usd.TimeCode(t)):
            raise RuntimeError('Could not key the bridge at frame %s.' % t)
        bridge_keys.append(t)
    for t,want in ((0,0.),(660,39.9288),(1400,134.112),(1520,134.112)):
        pos=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge).ExtractTranslation()
        if abs(pos[1]-bridge_world.ExtractTranslation()[1]-want)>.001:
            raise RuntimeError('Bridge height did not match the water at frame %s.' % t)
        for index in (1,2):
            pin=stage.GetPrimAtPath(path.AppendPath('TowerLever_%02d/LoadJoint' % index))
            p=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(pin).ExtractTranslation()
            if abs(p[1]-(tower0[1]+350+want))>.01:
                raise RuntimeError('Lever joint did not match bridge rise at frame %s.' % t)
except Exception:
    for t in bridge_keys:
        bridge_tr.ClearAtTime(Usd.TimeCode(t))
    stage.RemovePrim(path)
    print('Bridge concept failed; created group and new bridge keys were removed.')
    raise

print('Concept bridge lever lift created with two fixed supports and counterweights.')
print('Bridge rise follows water through 2100 and holds: 0, 39.929, 134.112 cm at frames 0, 660, 1400.')
print('Fictional conceptual animation only; no structural engineering or physics validation. Scene not saved.')
