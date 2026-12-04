"""Camera introduction, hologram work, and visible tricolour drone lights.

Run once with playback paused, after the facing-robot / wider-water update.
Animations are illustrative; this does not add sensor measurements or save.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Robot_Hologram_Tricolor_Lights_20261129'
PREV='/Future_Facing_Robot_Drone_Lights_Wide_Water_20261129'
LAB='/Separate_Scientist_Podium_20261126'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
GLOBE=LAB+'/Holographic_Research_20261126/Globe'
HOLO=LAB+'/Robot_Work_Hologram_20261129'
CRAFT='/Future_Visible_Manta_Research_Robot_20261128/Craft'
SURVEY='/Future_Aerial_And_Manta_20261128/Survey_Drone'
WATER='/World/Water'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3-2*x)
def pivot(point,axis,angle):
 p=Gf.Vec3d(*point)
 return Gf.Matrix4d(1).SetTranslate(-p)*Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(*axis),float(angle)))*Gf.Matrix4d(1).SetTranslate(p)

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The hologram and tricolour lights update is already present.')
 if not stage.GetPrimAtPath(PREV):raise RuntimeError('Apply the camera-facing robot and wider water update first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 station,rig,body,lab,globe,water,craft,survey=[need(stage,p) for p in (STATION,RIG,BODY,LAB,GLOBE,WATER,CRAFT,SURVEY)]
 move=rig.GetAttribute('xformOp:translate');yaw=rig.GetAttribute('xformOp:rotateY');wa=water.GetAttribute('xformOp:translate')
 if not all((move,yaw,wa)) or len(move.GetTimeSamples())<10 or len(wa.GetTimeSamples())<2:raise RuntimeError('Robot or sea-level animation is missing.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 # Include close keys so colour changes read as distinct flashes in playback.
 times=sorted(set([start,end]+move.GetTimeSamples()+wa.GetTimeSamples()+[start+i*3 for i in range(int((end-start)//3)+1)]+[start+(end-start)*p for p in (.14,.23,.24,.48,.50,.91)]))
 water_keys=wa.GetTimeSamples();water_before=[wa.Get(t) for t in water_keys]
 drone_attrs=[]
 for p in (craft,survey):
  for op in UsdGeom.Xformable(p).GetOrderedXformOps():
   a=op.GetAttr();keys=a.GetTimeSamples();drone_attrs.append((a,keys,[a.Get(t) for t in keys]))
 parent=UsdGeom.XformCache(start).GetLocalToWorldTransform(station)
 for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
  if (parent.TransformDir(axis)-axis).GetLength()>1e-5:raise RuntimeError('Unexpected robot station orientation.')
 legs=[];arms=[];heads=[]
 for part in body.GetChildren():
  n=part.GetName();side=1 if n.startswith('Right_') else -1 if n.startswith('Left_') else 0
  leg=part.GetAttribute('xformOp:transform:flightPose');gesture=part.GetAttribute('xformOp:transform:researchGesture')
  if side and leg and leg.GetTimeSamples():legs.append((side,any(k in n for k in ('shin_','ankle_','foot_','sole','toe_')),leg,leg.Get(leg.GetTimeSamples()[0])))
  if n in ('Head_helmet_shell','Helmet_crown_trim','Full_black_sensor_visor','Forward_sensor_band','Left_temple_pivot','Left_temple_cap','Right_temple_pivot','Right_temple_cap') and gesture and gesture.GetTimeSamples():heads.append((gesture,gesture.Get(gesture.GetTimeSamples()[0])))
  elif side and gesture and gesture.GetTimeSamples():arms.append((side,any(k in n for k in ('forearm_','wrist_','palm','finger_','thumb','arm_indicator')),gesture,gesture.Get(gesture.GetTimeSamples()[0])))
 if len(legs)<16 or len(arms)<20 or len(heads)<4:raise RuntimeError('The expected articulated robot parts are missing.')
 feet=[need(stage,BODY+'/'+n) for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 front_yaw=float(yaw.Get(Usd.TimeCode(start)))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  def material(name,color,metal=.0,rough=.3):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);sh=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(c*.1 for c in color)));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  globe_mat,globe_shader=material('GlobeGlow',(.12,.75,.83))
  amber_mat,amber_shader=material('WorkDisplayGlow',(1.,.38,.04))
  for path in (GLOBE+'/Grid',GLOBE+'/AnimatedScan_20261126/BrightScan',GLOBE+'/OrbitAccent_20261126/OrbitArcs',GLOBE+'/OrbitAccent_20261126/Tracer'):
   p=need(stage,path);UsdShade.MaterialBindingAPI.Apply(p).Bind(globe_mat)
  for path in (HOLO+'/Frame',HOLO+'/Bars',HOLO+'/ScanLine/Line'):
   p=need(stage,path);UsdShade.MaterialBindingAPI.Apply(p).Bind(amber_mat)
  slice_path=GLOBE+'/MovingScanSlice_20261129'
  if stage.GetPrimAtPath(slice_path):raise RuntimeError('The hologram scan slice already exists.')
  sl=UsdGeom.Xform.Define(stage,slice_path);sl_move=sl.AddTranslateOp();line=UsdGeom.BasisCurves.Define(stage,slice_path+'/Ring');line.CreateTypeAttr('linear');line.CreateCurveVertexCountsAttr(Vt.IntArray([65]));line.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(30*math.cos(2*math.pi*i/64),0,30*math.sin(2*math.pi*i/64)) for i in range(65)]));line.CreateWidthsAttr(Vt.FloatArray([1.8]));line.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(line.GetPrim()).Bind(globe_mat)
  shades=[]
  palette=(('Red',(.96,.015,.008)),('Green',(.015,.95,.055)),('Amber',(1.,.36,.015)))
  for drone_name,drone,offset in (('Patrol',craft,0),('Survey',survey,11)):
   mats=[]
   for name,color in palette:
    mat,shader=material(drone_name+name,color,.18,.22);mats.append(mat);shades.append((shader,color,name,offset,drone_name))
   lenses=need(stage,str(drone.GetPath())+'/Blinking_Sensors_20261129')
   for i in range(4):
    lens=need(stage,str(lenses.GetPath())+'/Lens_%d'%i);UsdShade.MaterialBindingAPI.Apply(lens).Bind(mats[0 if i==0 else 1 if i==1 else 2]);radius=lens.GetAttribute('radius')
    if radius:radius.Set(max(float(radius.Get()),8. if drone_name=='Patrol' else 6.5))
  for t in times:
   p=(t-start)/(end-start);turn=smooth((p-.14)/.09);distance=smooth((p-.24)/.24);walk=math.sin(math.pi*distance)**.5 if 0<distance<1 else 0.;phase=2*math.pi*distance*.9
   for side,lower,attr,base in legs:
    hip=side*14*math.sin(phase)*walk;knee=14*max(0.,side*math.sin(phase))*walk;action=pivot((side*.105,-.004,.565),(1,0,0),knee) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.102,0,.95),(1,0,0),hip),Usd.TimeCode(t))
   work=smooth((p-.48)/.06)*(1-smooth((p-.91)/.06));wave=math.sin(2*math.pi*(p-.50)*10)
   for side,lower,attr,base in arms:
    lift=side*8*math.sin(phase)*walk+((-48+7*wave)*work if side==1 else (-18+3*wave)*work);bend=(15*work if side==1 else 7*work)
    action=pivot((side*.267,-.008,1.205),(1,0,0),bend) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.203,0,1.438),(1,0,0),lift),Usd.TimeCode(t))
   for attr,base in heads:attr.Set(base*pivot((0,0,1.59),(0,0,1),5*math.sin(2*math.pi*p*3)*work),Usd.TimeCode(t))
   yaw.Set(front_yaw-180*turn,Usd.TimeCode(t))
   c=UsdGeom.XformCache(Usd.TimeCode(t));lm=c.GetLocalToWorldTransform(lab);sp=c.GetLocalToWorldTransform(station).ExtractTranslation();target=lm.Transform(Gf.Vec3d(185-45*distance,0,-190));v=target-sp;move.Set(type(move.Get(t))(*v),Usd.TimeCode(t))
   bc=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']);low=min(bc.ComputeWorldBound(f).ComputeAlignedRange().GetMin()[1] for f in feet);v=move.Get(t);move.Set(type(v)(v[0],v[1]+target[1]-low,v[2]),Usd.TimeCode(t))
   scan=20*math.sin(2*math.pi*p*5);sl_move.Set(Gf.Vec3d(0,scan,0),Usd.TimeCode(t))
   glow=.65+.25*math.sin(2*math.pi*p*4)**2+.25*work;globe_shader.GetInput('emissiveColor').Set(Gf.Vec3f(.12*glow,.75*glow,.83*glow),Usd.TimeCode(t));amber_shader.GetInput('emissiveColor').Set(Gf.Vec3f(.75*glow,.27*glow,.025*glow),Usd.TimeCode(t))
   frame=t-start
   for shader,color,name,offset,drone_name in shades:
    period=33 if name=='Red' else 45 if name=='Green' else (24 if drone_name=='Survey' and (.32<=p<=.45 or .62<=p<=.74) else 60)
    duration=9 if name!='Amber' else 12
    lit=((frame+offset)%period)<duration
    diffuse=1. if lit else .035;emission=1.8 if lit else .012
    shader.GetInput('diffuseColor').Set(Gf.Vec3f(*(diffuse*c for c in color)),Usd.TimeCode(t));shader.GetInput('emissiveColor').Set(Gf.Vec3f(*(emission*c for c in color)),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_before:raise RuntimeError('The existing sea-level animation changed unexpectedly.')
  for attr,keys,values in drone_attrs:
   if attr.GetTimeSamples()!=keys or [attr.Get(t) for t in keys]!=values:raise RuntimeError('A drone flight path changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Illustrative hologram work and red, green and amber navigation/scan lights; no real sensor data.')
  print('Robot introduction, holograms and tricolour drone lights are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore scene changes; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
