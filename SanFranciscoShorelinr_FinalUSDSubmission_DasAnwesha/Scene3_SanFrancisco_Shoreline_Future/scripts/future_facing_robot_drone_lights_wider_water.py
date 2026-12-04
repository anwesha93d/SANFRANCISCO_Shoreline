"""Turn the lab robot toward the camera, refine drones and widen the water.

Run once on the open Future scene, with playback paused, after the clear-view
lab robot update. The drone lights are illustrative. The scene is not saved.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

MARK='/Future_Facing_Robot_Drone_Lights_Wide_Water_20261129'
PREV='/Future_Lab_Robot_Clear_Researchers_20261129'
LAB='/Separate_Scientist_Podium_20261126'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
CRAFT='/Future_Visible_Manta_Research_Robot_20261128/Craft'
SURVEY='/Future_Aerial_And_Manta_20261128/Survey_Drone'
WATER='/World/Water'
WATER_EXPANSION=1.5

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3-2*x)

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('This facing, drone and water update is already present.')
 if not stage.GetPrimAtPath(PREV):raise RuntimeError('Apply the clear-view lab robot update first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 station,rig,lab,water,craft,survey=[need(stage,p) for p in (STATION,RIG,LAB,WATER,CRAFT,SURVEY)]
 move=rig.GetAttribute('xformOp:translate');yaw=rig.GetAttribute('xformOp:rotateY');wa=water.GetAttribute('xformOp:translate');scale=water.GetAttribute('xformOp:scale')
 if not all((move,yaw,wa,scale)) or len(move.GetTimeSamples())<10 or len(wa.GetTimeSamples())<2 or scale.GetTimeSamples():raise RuntimeError('Robot or water transforms differ from the expected scene.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 times=move.GetTimeSamples();yaws={t:float(yaw.Get(t)) for t in times};water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys];old_scale=scale.Get()
 if not old_scale or min(float(old_scale[0]),float(old_scale[2]))<=0:raise RuntimeError('Water scale must be positive.')
 st=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(station)
 for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
  if (st.TransformDir(axis)-axis).GetLength()>1e-5:raise RuntimeError('The robot station orientation differs from the expected scene.')
 feet=[need(stage,BODY+'/'+n) for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 drone_attrs=[]
 for p in (craft,survey):
  for op in UsdGeom.Xformable(p).GetOrderedXformOps():
   a=op.GetAttr();keys=a.GetTimeSamples();drone_attrs.append((a,keys,[a.Get(t) for t in keys]))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  # Reverse approach direction, keeping the short walk on the same clear side
  # of the deck. The model's forward direction is rotated toward the camera.
  for t in times:
   p=(t-start)/(end-start);d=smooth((p-.12)/.28)
   yaw.Set(yaws[t]+180.,Usd.TimeCode(t))
   c=UsdGeom.XformCache(Usd.TimeCode(t));lm=c.GetLocalToWorldTransform(lab);sp=c.GetLocalToWorldTransform(station).ExtractTranslation()
   target=lm.Transform(Gf.Vec3d(125+60*d,0,-190));v=target-sp;move.Set(type(move.Get(t))(*v),Usd.TimeCode(t))
   b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']);low=min(b.ComputeWorldBound(f).ComputeAlignedRange().GetMin()[1] for f in feet)
   v=move.Get(t);move.Set(type(v)(v[0],v[1]+target[1]-low,v[2]),Usd.TimeCode(t))
  # Only horizontal water dimensions change; authored height keys and water
  # material bindings are untouched, as are the scene's projections.
  scale.Set(type(old_scale)(old_scale[0]*WATER_EXPANSION,old_scale[1],old_scale[2]*WATER_EXPANSION))
  def material(name,color,metal,rough,emission=(0,0,0)):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);s=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');s.CreateIdAttr('UsdPreviewSurface')
   s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m,s
  ceramic,_=material('PolishedCeramic',(.73,.78,.76),.42,.19)
  carbon,_=material('PolishedCarbon',(.035,.055,.06),.72,.15)
  pulse_a,sa=material('AmberBlink',(.8,.23,.025),.22,.22,(.08,.014,.001))
  pulse_b,sb=material('GoldBlink',(.95,.53,.08),.18,.22,(.05,.02,.002))
  for base,names,mat in ((CRAFT,('Upper_Housing','Left_Swept_Shell','Right_Swept_Shell'),ceramic),(CRAFT,('Buoyant_Hull','Front_Sensor','Aerial_Upgrade_20261129/RaisedCanopy'),carbon),(SURVEY,('WaterproofHull',),ceramic),(SURVEY,('LowerHull','TopPanel','Futuristic_Upgrade_20261129/SensorCanopy','Futuristic_Upgrade_20261129/UnderbodyGimbal'),carbon)):
   for name in names:UsdShade.MaterialBindingAPI.Apply(need(stage,base+'/'+name)).Bind(mat)
  def sensor(parent,name,pos,radius,mat):
   p=UsdGeom.Sphere.Define(stage,parent+'/'+name);p.CreateRadiusAttr(radius);p.AddTranslateOp().Set(Gf.Vec3d(*pos));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat)
  for base in (CRAFT,SURVEY):
   if stage.GetPrimAtPath(base+'/Blinking_Sensors_20261129'):raise RuntimeError('Drone sensor lights already exist.')
   UsdGeom.Xform.Define(stage,base+'/Blinking_Sensors_20261129')
  C=CRAFT+'/Blinking_Sensors_20261129';D=SURVEY+'/Blinking_Sensors_20261129'
  for i,(pos,mat) in enumerate((((84,26,0),pulse_a),((-40,27,-133),pulse_b),((-40,27,133),pulse_b),((-86,16,0),pulse_a))):sensor(C,'Lens_%d'%i,pos,5,mat)
  for i,(pos,mat) in enumerate((((48,12,-23),pulse_a),((48,12,23),pulse_a),((-44,12,-30),pulse_b),((-44,12,30),pulse_b))):sensor(D,'Lens_%d'%i,pos,4,mat)
  # Staggered emissive pulses make the status lights visible during flight.
  for t in times:
   p=(t-start)/(end-start);a=.10+.75*(.5+.5*math.cos(2*math.pi*p*9))**8;b=.08+.62*(.5+.5*math.cos(2*math.pi*p*9+math.pi))**8
   sa.GetInput('emissiveColor').Set(Gf.Vec3f(a,.27*a,.025*a),Usd.TimeCode(t));sb.GetInput('emissiveColor').Set(Gf.Vec3f(b,.49*b,.08*b),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values:raise RuntimeError('The sea-level animation changed unexpectedly.')
  for attr,keys,values in drone_attrs:
   if attr.GetTimeSamples()!=keys or [attr.Get(t) for t in keys]!=values:raise RuntimeError('A drone flight path changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Camera-facing robot, blinking drone sensors and expanded water; no sea-level data changed.')
  print('Robot facing, drone materials and wider water are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
