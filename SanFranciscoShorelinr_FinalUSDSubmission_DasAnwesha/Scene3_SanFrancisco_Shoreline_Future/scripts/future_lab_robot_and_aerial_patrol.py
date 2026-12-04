"""Replace sample collection with lab work and an aerial surveillance patrol.

Run once, with playback paused, in the open future scene after the lab robot
sample-assistant update. All movement and indicators are illustrative, not
real autonomous flight or sensor data. The scene is not saved automatically.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Lab_Robot_And_Aerial_Patrol_20261129'
LAB_UPDATE='/Future_Lab_Robot_Sample_Assistant_20261129'
LAB='/Separate_Scientist_Podium_20261126'
BODY='/Future_Humanoid_Research_Station_20261128/Robot/Asset/Waterfront_Research_Robot_V2'
CRAFT='/Future_Visible_Manta_Research_Robot_20261128/Craft'
SURVEY='/Future_Aerial_And_Manta_20261128/Survey_Drone'
OLD='/Future_Amber_Drone_Sample_Handoff_20261128'
WATER='/World/Water'
DECK='/World/Waterfront_Reference_Models/MOVING_overlook_deck'

def need(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3-2*x)
def hide(p):
 a=UsdGeom.Imageable(p).GetVisibilityAttr();a.Set('invisible')
 for t in a.GetTimeSamples():a.Set('invisible',Usd.TimeCode(t))
def pivot(v,angle):
 v=Gf.Vec3d(*v)
 return Gf.Matrix4d(1).SetTranslate(-v)*Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),angle))*Gf.Matrix4d(1).SetTranslate(v)

def apply(s):
 if not s:raise RuntimeError('Open the future waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The lab work and aerial patrol update is already present.')
 if UsdGeom.GetStageUpAxis(s)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 need(s,LAB_UPDATE)
 body,craft,survey,water,deck=[need(s,p) for p in (BODY,CRAFT,SURVEY,WATER,DECK)]
 move=craft.GetAttribute('xformOp:translate');yaw=craft.GetAttribute('xformOp:rotateY');bank=craft.GetAttribute('xformOp:rotateX');wa=water.GetAttribute('xformOp:translate')
 if not all((move,yaw,bank,wa)) or len(wa.GetTimeSamples())<2:raise RuntimeError('Expected drone or water animation is missing.')
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode())
 if end<=start or s.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 times=sorted(set([start,end]+move.GetTimeSamples()+wa.GetTimeSamples()+[start+i*5 for i in range(int((end-start)//5)+1)]))
 keys=wa.GetTimeSamples();before_water=[wa.Get(t) for t in keys]
 cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);wb=cache.ComputeWorldBound(water).ComputeAlignedRange();db=cache.ComputeWorldBound(deck).ComputeAlignedRange()
 if wb.IsEmpty() or db.IsEmpty():raise RuntimeError('Cannot measure the waterfront and water.')
 pm=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(craft.GetParent())
 for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
  if (pm.TransformDir(axis)-axis).GetLength()>1e-5:raise RuntimeError('The patrol drone has an unexpected parent transform.')
 # The loop runs along the long side of the waterfront and back; it stays
 # above the deck, research lab and people, and follows the existing rise.
 center_x=float(db.GetMax()[0])+350;center_z=(float(db.GetMin()[2])+float(db.GetMax()[2]))/2+550
 radius_x=200.;radius_z=(float(db.GetMax()[2])-float(db.GetMin()[2]))/2+500
 if not (wb.GetMin()[0]<center_x-radius_x and center_x+radius_x<wb.GetMax()[0] and wb.GetMin()[2]<center_z-radius_z and center_z+radius_z<wb.GetMax()[2]):raise RuntimeError('The patrol route would leave the water area.')
 surface0=float(wb.GetMax()[1]);water0=float(wa.Get(start)[1])
 arms=[]
 for part in body.GetChildren():
  n=part.GetName();side=1 if n.startswith('Right_') else -1 if n.startswith('Left_') else 0;a=part.GetAttribute('xformOp:transform:researchGesture')
  if side and a and a.GetTimeSamples():arms.append((side,any(x in n for x in ('forearm_','wrist_','palm','finger_','thumb','arm_indicator')),a,a.Get(a.GetTimeSamples()[0])))
 if len(arms)<20:raise RuntimeError('The lab robot arm controls are missing.')
 before=layer.ExportToString()
 try:
  root=UsdGeom.Scope.Define(s,MARK)
  for path in (OLD+'/SampleVial',OLD+'/RetrievalCable',LAB_UPDATE+'/TransferGuide',LAB+'/Lab_Robot_Equipment_20261129/ReceivingDock',LAB+'/Lab_Robot_Equipment_20261129/ReceivingPad',LAB+'/Lab_Robot_Equipment_20261129/DockLight',SURVEY+'/Probe',CRAFT+'/ScanPulse'):
   p=s.GetPrimAtPath(path)
   if p:hide(p)
  # Continuous work: walk to the analyser, use it, then signal the scientists.
  for t in times:
   p=(t-start)/(end-start);distance=smooth((p-.34)/.15);walking=math.sin(math.pi*distance)**.5 if 0<distance<1 else 0.;phase=2*math.pi*distance*1.35
   present=smooth((p-.72)/.07)*(1-smooth((p-.91)/.04))
   work=smooth((p-.47)/.05)*(1-smooth((p-.70)/.05));pulse=math.sin(2*math.pi*(p-.50)*12)
   for side,lower,attr,base in arms:
    lift=(-27 if side==1 else -12)*present+side*9*math.sin(phase)*walking
    if side==1:lift+=(-39+5*pulse)*work
    bend=(10*present+12*work) if side==1 else 4*present
    action=pivot((side*.267,-.008,1.205),bend) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.203,0,1.438),lift),Usd.TimeCode(t))
  def material(name,color,emit,metal=.4):
   m=UsdShade.Material.Define(s,MARK+'/'+name);sh=UsdShade.Shader.Define(s,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(emit*c for c in color)));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.3);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  dark,_=material('Carbon',(.045,.06,.065),.0,.65);ivory,_=material('Ceramic',(.72,.76,.71),.0,.35);amber,signal=material('Amber',(.96,.34,.035),.35,.2)
  def sphere(path,pos,scale,mat):
   p=UsdGeom.Sphere.Define(s,path);p.CreateRadiusAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*pos));p.AddScaleOp().Set(Gf.Vec3f(*scale));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat);return p
  def box(path,pos,size,mat):
   p=UsdGeom.Cube.Define(s,path);p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*pos));p.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat);return p
  def ring(path,r,y,mat):
   line=UsdGeom.BasisCurves.Define(s,path);line.CreateTypeAttr('linear');line.CreateCurveVertexCountsAttr(Vt.IntArray([49]));line.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(r*math.cos(2*math.pi*i/48),y,r*math.sin(2*math.pi*i/48)) for i in range(49)]));line.CreateWidthsAttr(Vt.FloatArray([2.2]));line.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(line.GetPrim()).Bind(mat)
  # Streamlined canopy, four ducted lift units and warm running lights make
  # the former surface craft read as an aircraft rather than a floating boat.
  C=CRAFT+'/Aerial_Upgrade_20261129';UsdGeom.Xform.Define(s,C)
  sphere(C+'/RaisedCanopy',(12,33,0),(48,14,27),dark)
  box(C+'/CanopyStripe',(20,46,0),(50,2,5),amber)
  sphere(C+'/SensorTurret',(67,5,0),(15,13,15),dark)
  sphere(C+'/SensorLens',(78,7,0),(5,7,7),amber)
  for i,(x,z) in enumerate(((-38,-108),(-38,108),(32,-86),(32,86))):
   path=C+'/LiftPod_%d'%i;p=UsdGeom.Xform.Define(s,path);p.AddTranslateOp().Set(Gf.Vec3d(x,23,z))
   sphere(path+'/Housing',(0,0,0),(24,6,24),dark);ring(path+'/AmberRim',23,4,amber)
   rotor=UsdGeom.Xform.Define(s,path+'/Rotor');turn=rotor.AddRotateYOp();box(path+'/Rotor/BladeA',(0,7,0),(36,1.5,4),ivory);box(path+'/Rotor/BladeB',(0,7,0),(4,1.5,36),ivory)
   turn.Set(0,Usd.TimeCode(start));turn.Set((1 if i%2 else -1)*360*28,Usd.TimeCode(end))
  for name in ('Sensor_Optic','Left_Wing_Sensor','Right_Wing_Sensor'):
   p=s.GetPrimAtPath(CRAFT+'/'+name)
   if p:UsdShade.MaterialBindingAPI.Apply(p).Bind(amber)
  # Refine the original compact quadcopter without replacing its motion.
  D=SURVEY+'/Futuristic_Upgrade_20261129';UsdGeom.Xform.Define(s,D)
  sphere(D+'/SensorCanopy',(8,23,0),(25,8,18),dark)
  box(D+'/CanopyAmber',(8,31,0),(28,2,4),amber)
  sphere(D+'/UnderbodyGimbal',(28,-17,0),(9,9,9),dark)
  sphere(D+'/GimbalLens',(34,-19,0),(4,4,5),amber)
  for i in range(4):
   path=D+'/RotorAccent_%d'%i;p=UsdGeom.Xform.Define(s,path);x,z=((-47,-42),(-47,42),(47,-42),(47,42))[i];p.AddTranslateOp().Set(Gf.Vec3d(x,10,z));ring(path+'/Rim',21,0,amber)
  previous=None
  for t in times:
   p=(t-start)/(end-start);theta=2*math.pi*p
   x=center_x+radius_x*math.sin(theta);z=center_z+radius_z*math.cos(theta)
   y=surface0+float(wa.Get(Usd.TimeCode(t))[1])-water0+500+3*math.sin(2*theta)
   v=move.Get(Usd.TimeCode(t));move.Set(type(v)(x,y,z),Usd.TimeCode(t))
   heading=math.degrees(math.atan2(radius_z*math.sin(theta),radius_x*math.cos(theta)))
   if previous is not None:
    while heading-previous>180:heading-=360
    while heading-previous<-180:heading+=360
   previous=heading;yaw.Set(float(heading),Usd.TimeCode(t));bank.Set(float(4*math.sin(theta)),Usd.TimeCode(t))
   strength=.17+.10*(.5+.5*math.sin(theta*8));signal.GetInput('emissiveColor').Set(Gf.Vec3f(.96*strength,.34*strength,.035*strength),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=keys or [wa.Get(t) for t in keys]!=before_water:raise RuntimeError('Existing water animation changed unexpectedly.')
  root.GetPrim().SetCustomDataByKey('description','Illustrative lab work and continuous surveillance flight; no real data or autonomous control.')
  print('Lab work and the aerial surveillance patrol are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
