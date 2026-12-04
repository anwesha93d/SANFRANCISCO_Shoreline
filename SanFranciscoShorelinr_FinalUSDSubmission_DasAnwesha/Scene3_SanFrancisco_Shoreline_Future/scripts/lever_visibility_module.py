"""Add readable, true-angle indicators to the existing concept levers.

Only new geometry and materials are authored. The pointers use the existing
lever's exact rotation samples; no bridge motion or water data is altered.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

ROOT = Sdf.Path('/Concept_GoldenGate_LeverLift')
LOOKS = ROOT.AppendChild('MotionVisibility')
TIMES = [float(i) for i in range(0,1401,20)] + [1520.0]
GLYPHS = {
 'A': ['01110','10001','10001','11111','10001','10001','10001'],
 'N': ['10001','11001','10101','10011','10001','10001','10001'],
 'G': ['01110','10001','10000','10111','10001','10001','01110'],
 'L': ['10000','10000','10000','10000','10000','10000','11111'],
 'E': ['11111','10000','10000','11110','10000','10000','11111'],
 '0': ['01110','10001','10011','10101','11001','10001','01110'],
 '2': ['01110','10001','00001','00010','00100','01000','11111'],
 '4': ['00010','00110','01010','10010','11111','00010','00010'],
}

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront stage first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60)>1e-6 or abs(stage.GetEndTimeCode()-1520)>1e-6: raise RuntimeError('Expected the 0–1520 forward timeline.')
    concept=stage.GetPrimAtPath(ROOT)
    if not concept or stage.GetPrimAtPath(LOOKS): raise RuntimeError('The concept lever is missing or indicators already exist.')
    water=stage.GetPrimAtPath('/World/Water');bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    if not water or not bridge: raise RuntimeError('Water or bridge not found.')
    items=[]
    for number in (1,2):
        parent=ROOT.AppendChild('TowerLever_%02d'%number)
        beam=stage.GetPrimAtPath(parent.AppendChild('LeverBeam'))
        weight=stage.GetPrimAtPath(parent.AppendChild('Counterweight'))
        if not beam or not weight or not weight.IsA(UsdGeom.Cube): raise RuntimeError('Expected lever or counterweight missing.')
        if stage.GetPrimAtPath(parent.AppendChild('AngleGauge')) or stage.GetPrimAtPath(weight.GetPath().AppendChild('VisibilityAccent')): raise RuntimeError('Lever indicators already exist.')
        a=beam.GetAttribute('xformOp:rotateX')
        if not a or a.GetTimeSamples()!=TIMES: raise RuntimeError('Lever motion differs from the expected timeline.')
        stack=a.GetPropertyStack()
        if not stack or stack[0].layer!=root: raise RuntimeError('A stronger layer controls lever motion.')
        vals=[a.Get(Usd.TimeCode(t)) for t in TIMES]
        if any(v is None for v in vals) or abs(vals[0])>.001 or abs(vals[-1]+37.5606)>.01: raise RuntimeError('Lever angle differs from the expected scene.')
        if any(vals[i]>vals[i-1]+.001 for i in range(1,len(vals))): raise RuntimeError('Lever angle is not progressing as expected.')
        items.append((parent,weight.GetPath(),a,vals))
    attrs=[water.GetAttribute('xformOp:translate'), bridge.GetAttribute('xformOp:translate')]
    if any(not a for a in attrs): raise RuntimeError('Water or bridge motion is missing.')
    checkpoints=(0,660,1400,1520)
    before=[[a.Get(Usd.TimeCode(t)) for t in checkpoints] for a in attrs]
    return {'stage':stage,'items':items,'attrs':attrs,'before':before,'applied':False}

def _material(stage,name,color,emission=None):
    m=UsdShade.Material.Define(stage,LOOKS.AppendChild(name))
    s=UsdShade.Shader.Define(stage,m.GetPath().AppendChild('Surface'))
    s.CreateIdAttr('UsdPreviewSurface')
    s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.55)
    if emission is not None: s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface')
    return m

def _bind(prim,material):
    UsdShade.MaterialBindingAPI.Apply(prim).Bind(material)

def _box(stage,path,pos,size,material):
    cube=UsdGeom.Cube.Define(stage,path);cube.CreateSizeAttr(1.0)
    cube.AddTranslateOp().Set(Gf.Vec3d(*pos));cube.AddScaleOp().Set(Gf.Vec3f(*size))
    _bind(cube.GetPrim(),material)
    return cube

def _text(stage,path,text,x,zcenter,ybottom,pixel,material,mirror):
    width=(len(text)*6-1)*pixel
    points=[];counts=[];indices=[]
    for colchar,ch in enumerate(text):
        for row,line in enumerate(GLYPHS[ch]):
            for col,val in enumerate(line):
                if val!='1': continue
                u=(colchar*6+col)*pixel-width/2
                z=zcenter + (-u if mirror else u)
                y=ybottom+(6-row)*pixel
                start=len(points)
                points.extend([Gf.Vec3f(x,y,z),Gf.Vec3f(x,y+pixel*.85,z),Gf.Vec3f(x,y+pixel*.85,z+pixel*.85),Gf.Vec3f(x,y,z+pixel*.85)])
                counts.append(4);indices.extend([start,start+1,start+2,start+3])
    mesh=UsdGeom.Mesh.Define(stage,path)
    mesh.CreatePointsAttr(Vt.Vec3fArray(points));mesh.CreateFaceVertexCountsAttr(Vt.IntArray(counts));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(indices))
    mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
    _bind(mesh.GetPrim(),material)

def rollback(stage,plan):
    if plan.get('stage')!=stage: raise RuntimeError('Invalid lever visibility plan.')
    for parent,weight,attr,vals in plan['items']:
        for path in (parent.AppendChild('AngleGauge'),weight.AppendChild('VisibilityAccent')):
            if stage.GetPrimAtPath(path): stage.RemovePrim(path)
    if stage.GetPrimAtPath(LOOKS): stage.RemovePrim(LOOKS)
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied'): raise RuntimeError('Invalid or applied lever visibility plan.')
    try:
        UsdGeom.Scope.Define(stage,LOOKS)
        dark=_material(stage,'Dial',(.015,.025,.035))
        yellow=_material(stage,'MovingAccent',(.95,.36,.035),(.30,.08,.005))
        white=_material(stage,'DialMarkings',(.85,.91,.92),(.15,.17,.18))
        for parent,weight,beam_attr,values in plan['items']:
            gauge=parent.AppendChild('AngleGauge');UsdGeom.Xform.Define(stage,gauge)
            pointer=UsdGeom.Xform.Define(stage,gauge.AppendChild('Pointer'))
            angle=pointer.AddRotateXOp();angle.Set(float(values[0]))
            for t,v in zip(TIMES,values):
                if not angle.Set(float(v),Usd.TimeCode(t)): raise RuntimeError('Could not set pointer angle.')
            for side in (-1,1):
                sign='A' if side<0 else 'B';x=side*39.0
                disk=UsdGeom.Cylinder.Define(stage,gauge.AppendChild('Dial'+sign));disk.CreateAxisAttr('X');disk.CreateRadiusAttr(70.0);disk.CreateHeightAttr(3.0);disk.AddTranslateOp().Set(Gf.Vec3d(x,0,0));_bind(disk.GetPrim(),dark)
                _box(stage,pointer.GetPath().AppendChild('Needle'+sign),(side*42.0,0,29.0),(4,5,58),yellow)
                _text(stage,gauge.AppendChild('Label'+sign),'ANGLE',side*42,0,78,2.0,white,side<0)
                for label,y,z in [('0',-6,82),('20',25,78),('40',51,61)]:
                    _text(stage,gauge.AppendChild('Tick'+label+sign),label,side*42,z,y,1.25,white,side<0)
            acc=weight.AppendChild('VisibilityAccent');UsdGeom.Xform.Define(stage,acc)
            for i,(pos,size) in enumerate([((.506,0,0),(.012,.85,.85)),((-.506,0,0),(.012,.85,.85)),((0,0,.506),(.85,.85,.012)),((0,0,-.506),(.85,.85,.012))]):
                _box(stage,acc.AppendChild('Face%02d'%i),pos,size,yellow)
            for t,v in zip(TIMES,values):
                if abs(angle.Get(Usd.TimeCode(t))-v)>.0001: raise RuntimeError('Pointer differs from actual lever angle.')
        for attr,old in zip(plan['attrs'],plan['before']):
            if any(attr.Get(Usd.TimeCode(t))!=v for t,v in zip((0,660,1400,1520),old)): raise RuntimeError('Bridge or water motion changed.')
        plan['applied']=True
    except Exception:
        rollback(stage,plan)
        raise
    print('Added actual-angle gauges and high-contrast counterweights; original bridge and water motion unchanged.')

