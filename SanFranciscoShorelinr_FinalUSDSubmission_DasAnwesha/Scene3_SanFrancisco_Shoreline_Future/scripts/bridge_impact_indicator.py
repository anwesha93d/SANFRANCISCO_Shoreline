"""Add an exact-height visual reference to the existing concept bridge.

Import is read-only; the coordinator calls preflight/apply/rollback.  The
fixed scale reads the bridge's actual motion; it does not alter its keys.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

BRIDGE = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
WATER = Sdf.Path('/World/Water')
CONCEPT = Sdf.Path('/Concept_GoldenGate_LeverLift')
GUIDE = CONCEPT.AppendChild('ActualBridgeRiseGuide')
MARKER = BRIDGE.AppendChild('ActualBridgeRiseMarker')
TIMES = [float(i) for i in range(0,1401,200)] + [1520.0]
RISE = [0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]

def preflight(stage, viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront scene and viewport first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60.)>1e-8 or abs(stage.GetEndTimeCode()-1520.)>1e-8: raise RuntimeError('Expected the forward 0–1520 timeline.')
    bridge=stage.GetPrimAtPath(BRIDGE);water=stage.GetPrimAtPath(WATER);concept=stage.GetPrimAtPath(CONCEPT)
    road=stage.GetPrimAtPath(BRIDGE.AppendChild('road'))
    if not bridge or not bridge.IsLoaded() or not road or not water or not concept: raise RuntimeError('Expected loaded bridge, road, water and concept mechanism.')
    if bridge.IsInstanceable() or bridge.IsInstanceProxy() or stage.GetPrimAtPath(GUIDE) or stage.GetPrimAtPath(MARKER): raise RuntimeError('Indicator already exists or bridge is instanced.')
    bt=bridge.GetAttribute('xformOp:translate');wt=water.GetAttribute('xformOp:translate')
    if not bt or not wt or bt.GetTimeSamples()!=TIMES or wt.GetTimeSamples()!=TIMES: raise RuntimeError('Bridge/water time samples differ from expected.')
    b0=bt.Get(0);w0=wt.Get(0)
    if b0 is None or w0 is None: raise RuntimeError('Starting positions unavailable.')
    for t,amount in zip(TIMES,RISE):
        b=bt.Get(t);w=wt.Get(t)
        if b is None or w is None or abs(b[1]-b0[1]-amount)>.001 or abs(w[1]-w0[1]-amount)>.001:
            raise RuntimeError('Bridge and water do not match at frame %s.'%t)
    cache=UsdGeom.XformCache(Usd.TimeCode(0));world=cache.GetLocalToWorldTransform(bridge)
    if abs(world.GetDeterminant())<1e-12: raise RuntimeError('Bridge transform is not invertible.')
    baseline=world.ExtractTranslation()
    for t,amount in zip(TIMES,RISE):
        m=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge)
        if any(abs(m[i][j]-world[i][j])>1e-6 for i in range(3) for j in range(3)): raise RuntimeError('Bridge orientation or scale changes over time.')
        delta=m.ExtractTranslation()-baseline
        if (delta-Gf.Vec3d(0,amount,0)).GetLength()>.001: raise RuntimeError('Unexpected bridge world movement.')
    concept_m=cache.GetLocalToWorldTransform(concept)
    if any(abs(concept_m[i][j]-(1. if i==j else 0.))>1e-6 for i in range(4) for j in range(4)): raise RuntimeError('Concept mechanism has an unexpected transform.')
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeRelativeBound(road,bridge).ComputeAlignedRange()
    if bbox.IsEmpty(): raise RuntimeError('Cannot measure the bridge roadway.')
    z=float(bbox.GetMax()[2])
    if not 60.<z<90.: raise RuntimeError('Unexpected bridge roadway height.')
    try:
        view=Gf.Matrix4d(viewport.view);projection=Gf.Matrix4d(viewport.projection)
        camera=view.GetInverse();eye=camera.Transform(Gf.Vec3d(0,0,0))
    except Exception as error: raise RuntimeError('Cannot read the active viewport camera: '+str(error))
    candidates=[]
    for x in (-640.,640.):
        p=world.Transform(Gf.Vec3d(x,0,z));q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
        if q[3]>1e-6: candidates.append((q[0]/q[3],p))
    if not candidates: raise RuntimeError('Neither bridge tower is visible from this camera.')
    _,tower=max(candidates,key=lambda a:a[0])
    toward=Gf.Vec3d(eye[0]-tower[0],0,eye[2]-tower[2])
    if toward.GetLength()<1e-6: raise RuntimeError('Cannot determine the camera direction.')
    toward.Normalize();right=Gf.Cross(Gf.Vec3d(0,1,0),toward);right.Normalize()
    # Face the camera, offset from the selected tower to keep the bridge clear.
    pos=tower+toward*115.+right*100.
    import math
    yaw=math.degrees(math.atan2(toward[0],toward[2]))
    marker_world=pos - right*32. + toward*8.
    marker_local=world.GetInverse().Transform(marker_world)
    return {'stage':stage,'bridge':bridge,'water':water,'bt':bt,'wt':wt,
            'old_b':[bt.Get(Usd.TimeCode(t)) for t in TIMES],
            'old_w':[wt.Get(Usd.TimeCode(t)) for t in TIMES],
            'pos':pos,'yaw':yaw,'marker_local':marker_local,'base_y':marker_world[1],
            'timeline':(stage.GetStartTimeCode(),stage.GetEndTimeCode()),'applied':False}

def _material(stage,path,color,emission=None):
    mat=UsdShade.Material.Define(stage,path);shader=UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.6)
    if emission: shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');return mat

def _cube(stage,path,pos,size,material):
    cube=UsdGeom.Cube.Define(stage,path);cube.CreateSizeAttr(1.);cube.AddTranslateOp().Set(Gf.Vec3d(*pos));cube.AddScaleOp().Set(Gf.Vec3f(*size))
    UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(material);return cube

GLYPHS={'0':['01110','10001','10011','10101','11001','10001','01110'], '1':['00100','01100','00100','00100','00100','00100','01110'], '2':['01110','10001','00001','00010','00100','01000','11111'], '3':['11110','00001','00001','01110','00001','00001','11110'], 'R':['11110','10001','10001','11110','10100','10010','10001'], 'I':['01110','00100','00100','00100','00100','00100','01110'], 'S':['01111','10000','10000','01110','00001','00001','11110'], 'E':['11111','10000','10000','11110','10000','10000','11111']}

def _text(stage,path,text,x,y,pixel,material):
    points=[];counts=[];indices=[]
    for k,ch in enumerate(text):
        for row,line in enumerate(GLYPHS[ch]):
            for col,val in enumerate(line):
                if val!='1': continue
                u=x+(k*6+col)*pixel;v=y+(6-row)*pixel;n=len(points)
                points.extend([Gf.Vec3f(u,v,3),Gf.Vec3f(u+pixel*.85,v,3),Gf.Vec3f(u+pixel*.85,v+pixel*.85,3),Gf.Vec3f(u,v+pixel*.85,3)])
                counts.append(4);indices.extend([n,n+1,n+2,n+3])
    p=UsdGeom.Mesh.Define(stage,path);p.CreatePointsAttr(Vt.Vec3fArray(points));p.CreateFaceVertexCountsAttr(Vt.IntArray(counts));p.CreateFaceVertexIndicesAttr(Vt.IntArray(indices));p.CreateSubdivisionSchemeAttr('none');p.CreateDoubleSidedAttr(True)
    UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(material)

def rollback(stage,plan):
    if plan.get('stage')!=stage: raise RuntimeError('Invalid indicator plan.')
    for path in (MARKER,GUIDE):
        if stage.GetPrimAtPath(path): stage.RemovePrim(path)
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied'): raise RuntimeError('Invalid or applied indicator plan.')
    try:
        root=UsdGeom.Xform.Define(stage,GUIDE);root.AddTranslateOp().Set(plan['pos']);root.AddRotateYOp().Set(plan['yaw'])
        dark=_material(stage,GUIDE.AppendPath('Looks/Dark'),(.025,.04,.05))
        white=_material(stage,GUIDE.AppendPath('Looks/Labels'),(.85,.91,.92),(.12,.15,.16))
        accent=_material(stage,GUIDE.AppendPath('Looks/Marker'),(.02,.85,.95),(.02,.45,.55))
        _cube(stage,GUIDE.AppendChild('Panel'),(0,67.,0),(105.,214.,3.),dark)
        _cube(stage,GUIDE.AppendChild('Post'),(0,-80.,-2),(8.,160.,8.),dark)
        for label,y in (('2030',0.),('2100',134.112)):
            _cube(stage,GUIDE.AppendChild('Tick'+label),(24.,y,3),(12.,2.5,2.),white)
            _text(stage,GUIDE.AppendChild('Year'+label),label,-2.,y-6.,1.8,white)
        _text(stage,GUIDE.AppendChild('Title'),'RISE',-30.,162.,2.1,white)
        marker=UsdGeom.Sphere.Define(stage,MARKER);marker.CreateRadiusAttr(14.)
        marker.AddTranslateOp().Set(plan['marker_local']);UsdShade.MaterialBindingAPI.Apply(marker.GetPrim()).Bind(accent)
        for t,expected in zip(TIMES,RISE):
            actual=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(marker.GetPrim()).ExtractTranslation()
            if abs(actual[1]-plan['base_y']-expected)>.002: raise RuntimeError('Moving marker differs from bridge rise at frame %s.'%t)
        for a,values in ((plan['bt'],plan['old_b']),(plan['wt'],plan['old_w'])):
            if a.GetTimeSamples()!=TIMES or any(a.Get(Usd.TimeCode(t))!=v for t,v in zip(TIMES,values)): raise RuntimeError('Bridge or water animation changed.')
        if (stage.GetStartTimeCode(),stage.GetEndTimeCode())!=plan['timeline']: raise RuntimeError('Timeline changed.')
        plan['applied']=True
    except Exception:
        rollback(stage,plan);raise
    print('Added fixed 2030/2100 bridge rise reference and moving cyan marker; no elevation exaggeration.')

