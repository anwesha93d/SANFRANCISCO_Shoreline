"""Add a calibrated sea-level-rise thermometer to the research deck.

The fill displays centimetres of rise relative to 2030, using the exact
time-sampled translation of the scene water. This preview does not save.
"""
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

DECK=Sdf.Path('/Research_Water_Level_Deck_20261124')
METER=DECK.AppendChild('Calibrated_Rise_Thermometer')
WATER=Sdf.Path('/World/Water')
TIMES=(0,160,320,480,640,800,960,1120,1240)
RISES=(0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112)
SCALE=1.5
BASE=91.

# Compact stroke-pixel lettering is embedded as geometry; no external fonts.
GLYPHS={
 'A':('01110','10001','10001','11111','10001','10001','10001'),
 'C':('01111','10000','10000','10000','10000','10000','01111'),
 'D':('11110','10001','10001','10001','10001','10001','11110'),
 'E':('11111','10000','10000','11110','10000','10000','11111'),
 'I':('11111','00100','00100','00100','00100','00100','11111'),
 'L':('10000','10000','10000','10000','10000','10000','11111'),
 'M':('10001','11011','10101','10101','10001','10001','10001'),
 'N':('10001','11001','10101','10011','10001','10001','10001'),
 'O':('01110','10001','10001','10001','10001','10001','01110'),
 'R':('11110','10001','10001','11110','10100','10010','10001'),
 'S':('01111','10000','10000','01110','00001','00001','11110'),
 'V':('10001','10001','10001','10001','10001','01010','00100'),
 '0':('01110','10001','10011','10101','11001','10001','01110'),
 '1':('00100','01100','00100','00100','00100','00100','01110'),
 '2':('01110','10001','00001','00010','00100','01000','11111'),
 '3':('11110','00001','00001','01110','00001','00001','11110'),
 '5':('11111','10000','10000','11110','00001','00001','11110'),
 '/':('00001','00010','00010','00100','01000','01000','10000'),
 ' ':('00000',)*7,
}

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('thermometer_guard',str(path))
    if not spec or not spec.loader:raise RuntimeError('Missing scene safety helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _mat(stage,name,color,emission=None,metal=0.):
    p=METER.AppendPath('Looks/'+name)
    m=UsdShade.Material.Define(stage,p);s=UsdShade.Shader.Define(stage,p.AppendChild('Surface'))
    s.CreateIdAttr('UsdPreviewSurface');s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.55);s.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    if emission is not None:s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m

def _cube(stage,name,pos,size,mat):
    c=UsdGeom.Cube.Define(stage,METER.AppendChild(name));c.CreateSizeAttr(1.)
    c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size))
    if not UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat):raise RuntimeError('Cannot bind meter material.')
    return c

def _text(stage,name,value,x,y,pixel,mat):
    verts=[];faces=[]
    for col,ch in enumerate(value):
        if ch not in GLYPHS:raise RuntimeError('Missing letter in thermometer font: '+ch)
        for row,line in enumerate(GLYPHS[ch]):
            for bit,on in enumerate(line):
                if on!='1':continue
                xx=x+(col*5.25+bit)*pixel; yy=y+(6-row)*pixel; w=pixel*.88
                base=len(verts);verts.extend((Gf.Vec3f(xx,yy,10.5),Gf.Vec3f(xx+w,yy,10.5),Gf.Vec3f(xx+w,yy+w,10.5),Gf.Vec3f(xx,yy+w,10.5)));faces.append((base,base+1,base+2,base+3))
    m=UsdGeom.Mesh.Define(stage,METER.AppendChild(name));m.CreatePointsAttr(Vt.Vec3fArray(verts))
    m.CreateFaceVertexCountsAttr(Vt.IntArray([4]*len(faces)));m.CreateFaceVertexIndicesAttr(Vt.IntArray([i for f in faces for i in f]));m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True)
    if not UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat):raise RuntimeError('Cannot bind meter label.')
    return m

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the centimeter Y-up waterfront timeline.')
    deck=stage.GetPrimAtPath(DECK);water=stage.GetPrimAtPath(WATER)
    if not deck or not water:raise RuntimeError('The research deck and water must be present before the meter.')
    if stage.GetPrimAtPath(METER):raise RuntimeError('The calibrated thermometer is already present.')
    if UsdGeom.Xformable(deck).GetResetXformStack():raise RuntimeError('Unexpected research deck transform.')
    w=water.GetAttribute('xformOp:translate')
    if not w or w.GetTimeSamples()!=list(map(float,TIMES)):raise RuntimeError('The water rise timeline differs from expected.')
    base=w.Get(0)
    if any(abs(w.Get(t)[1]-base[1]-r)>.002 for t,r in zip(TIMES,RISES)):raise RuntimeError('Water values differ from the calibrated thermometer.')
    transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(deck)
    if abs(transform.GetDeterminant())<1e-9:raise RuntimeError('The research deck transform is invalid.')
    # Face the camera-side (+X). Relative to the 5 m deck, the thermometer is
    # at the near short end, leaving the scientists the center of the platform.
    parent_origin=transform.ExtractTranslation()
    if abs(parent_origin[0]-850.)>5 or abs(parent_origin[2]-1820.)>5:raise RuntimeError('Research deck is not at the expected site.')
    # Scale the authored panel to 1.5 m wide and 3.3 m tall so it reads
    # from the waterfront camera without towering over the research deck.
    scaling=Gf.Matrix4d(1.);scaling.SetScale(Gf.Vec3d(.75))
    rotation=Gf.Matrix4d(1.);rotation.SetRotate(Gf.Rotation(Gf.Vec3d(0,1,0),90.))
    target=scaling*rotation;target.SetTranslateOnly(parent_origin+Gf.Vec3d(195.,0.,-145.))
    local=target*transform.GetInverse()
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'local':local,'helper':helper,'snapshot':helper._snapshot(stage),'samples':tuple((t,float(w.Get(t)[1]-base[1])) for t in TIMES)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore the prior scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(METER):raise RuntimeError('The research deck changed after the meter check.')
    try:
        p=UsdGeom.Xform.Define(stage,METER);p.AddTransformOp().Set(plan['local'])
        p.GetPrim().SetCustomDataByKey('description','Thermometer displays centimeters of sea-level rise relative to 2030, matching the scene water curve.')
        UsdGeom.Scope.Define(stage,METER.AppendChild('Looks'))
        body=_mat(stage,'Frame',(.045,.075,.09),metal=.2);face=_mat(stage,'Face',(.012,.025,.032))
        edge=_mat(stage,'TickMarks',(.7,.78,.78),(.08,.09,.09));fill=_mat(stage,'RiseCyan',(.03,.55,.68),(.015,.22,.26))
        _cube(stage,'MainPanel',(0,220,0),(200,440,12),body)
        _cube(stage,'InsetFace',(0,220,6.5),(190,438,1),face)
        _cube(stage,'Post',(0,-30,-2),(22,60,24),body)
        _cube(stage,'Track',(-28,BASE+112.5,8),(39,225,2),body)
        _cube(stage,'TrackLeft',(-49,BASE+112.5,9),(3,228,3),edge)
        _cube(stage,'TrackRight',(-7,BASE+112.5,9),(3,228,3),edge)
        _cube(stage,'TrackTop',(-28,BASE+225,9),(42,3,3),edge)
        s=UsdGeom.Sphere.Define(stage,METER.AppendChild('Bulb'));s.CreateRadiusAttr(27.)
        s.AddTranslateOp().Set(Gf.Vec3d(-28,BASE-20,9));s.AddScaleOp().Set(Gf.Vec3f(1.,1.,.15));UsdShade.MaterialBindingAPI.Apply(s.GetPrim()).Bind(fill)
        level=UsdGeom.Cube.Define(stage,METER.AppendChild('RiseFill'));level.CreateSizeAttr(1.)
        tr=level.AddTranslateOp();sc=level.AddScaleOp();tr.Set(Gf.Vec3d(-28,BASE+.05,9.5));sc.Set(Gf.Vec3f(36,.1,2.5));UsdShade.MaterialBindingAPI.Apply(level.GetPrim()).Bind(fill)
        for t,r in plan['samples']:
            h=max(.1,SCALE*r);tr.Set(Gf.Vec3d(-28,BASE+h/2.,9.5),Usd.TimeCode(t));sc.Set(Gf.Vec3f(36,h,2.5),Usd.TimeCode(t))
        for value in (0,50,100,150):
            y=BASE+SCALE*value
            _cube(stage,'Tick_%d'%value,(1,y,9),(14,2.5,2),edge)
            _text(stage,'TickLabel_%d'%value,str(value),14,y-14,4.2,edge)
        _text(stage,'Title','SEA RISE',-90,409,4.25,edge)
        _text(stage,'Baseline','SINCE 2030',-94,382,3.6,edge)
        _text(stage,'Units','CM',38,350,4.2,edge)
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('The existing waterfront animation changed.')
    except Exception:rollback(stage,plan);raise
    print('Installed calibrated 0–150 cm rise thermometer on research deck; data matches water rise relative to 2030. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage(),preflight(omni.usd.get_context().get_stage()))
