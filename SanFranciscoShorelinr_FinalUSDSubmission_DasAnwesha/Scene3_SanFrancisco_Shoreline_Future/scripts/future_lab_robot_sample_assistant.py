"""Put the existing humanoid on the lab deck as a sample assistant.

Visual storytelling only: the transfer and analysis do not represent real
sensor data or a fluid simulation. Run once with playback paused in the open
future scene after the amber sample-handoff update. Does not save the scene.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

MARK='/Future_Lab_Robot_Sample_Assistant_20261129'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
WRIST=BODY+'/Right_wrist_actuator'
LAB='/Separate_Scientist_Podium_20261126'
DECK=LAB+'/Deck/Platform'
CRAFT='/Future_Visible_Manta_Research_Robot_20261128/Craft'
OLD='/Future_Amber_Drone_Sample_Handoff_20261128'
WATER='/World/Water'

def need(s,path):
 p=s.GetPrimAtPath(path)
 if not p: raise RuntimeError('Required scene element is missing: '+path)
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
 if not s:raise RuntimeError('Open the future scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The lab sample assistant has already been added.')
 if s.GetPrimAtPath(LAB+'/Lab_Robot_Equipment_20261129'):raise RuntimeError('The lab robot equipment already exists; inspect before running.')
 if UsdGeom.GetStageUpAxis(s)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 station,rig,body,wrist,lab,deck,craft,water,vial=[need(s,p) for p in (STATION,RIG,BODY,WRIST,LAB,DECK,CRAFT,WATER,OLD+'/SampleVial')]
 move=rig.GetAttribute('xformOp:translate');yaw=rig.GetAttribute('xformOp:rotateY');wa=water.GetAttribute('xformOp:translate')
 if not move or not yaw or not wa or len(wa.GetTimeSamples())<2:raise RuntimeError('Expected robot, water and animation are not available.')
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode())
 if end<=start or s.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('Expected a nonempty linear timeline.')
 water_times=wa.GetTimeSamples();water_before=[wa.Get(t) for t in water_times]
 times=sorted(set([start,end]+move.GetTimeSamples()+water_times+[start+5*i for i in range(int((end-start)//5)+1)]+[start+(end-start)*p for p in (.08,.23,.26,.32,.34,.49,.50,.55,.70,.75,.83,.95)]))
 legs=[];arms=[]
 for part in body.GetChildren():
  n=part.GetName();side=1 if n.startswith('Right_') else -1 if n.startswith('Left_') else 0
  f=part.GetAttribute('xformOp:transform:flightPose');a=part.GetAttribute('xformOp:transform:researchGesture')
  if side and f and f.GetTimeSamples():legs.append((side,any(x in n for x in ('shin_','ankle_','foot_','sole','toe_')),f,f.Get(f.GetTimeSamples()[0])))
  if side and a and a.GetTimeSamples():arms.append((side,any(x in n for x in ('forearm_','wrist_','palm','finger_','thumb','arm_indicator')),a,a.Get(a.GetTimeSamples()[0])))
 if len(legs)<16 or len(arms)<20:raise RuntimeError('Expected articulated robot parts are missing.')
 before=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(s,MARK)
  for child in station.GetChildren():
   if child.GetName() not in ('Robot','Looks'):hide(child)
  for path in (BODY+'/Mission_Thrusters_20261128','/Future_Robot_Flight_And_Lights_20261128/WaterScan','/Future_Robot_Flight_And_Lights_20261128/Hand_Probe',CRAFT+'/ScanPulse',OLD+'/RetrievalCable'):
   p=s.GetPrimAtPath(path)
   if p:hide(p)
  # Put equipment in the lab's own coordinate system so it follows the deck.
  equipment=UsdGeom.Xform.Define(s,LAB+'/Lab_Robot_Equipment_20261129')
  equipment.GetPrim().SetCustomDataByKey('description','Illustrative analyser and sample receiving dock; no measurements are produced.')
  def mat(name,color,emission):
   m=UsdShade.Material.Define(s,MARK+'/'+name);sh=UsdShade.Shader.Define(s,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(.25)
   sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  dark,_=mat('Graphite',(.055,.08,.09),(.0,.0,.0));metal,_=mat('PaleMetal',(.47,.50,.48),(.0,.0,.0));amber,glow=mat('AmberSignal',(.95,.42,.045),(.05,.012,.001))
  E=equipment.GetPath().pathString
  def box(name,pos,size,material):
   p=UsdGeom.Cube.Define(s,E+'/'+name);p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*pos));p.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(material);return p
  box('AnalyserBase',(120,48,-112),(50,96,50),dark)
  box('AnalyserTop',(120,98,-112),(52,7,52),metal)
  box('AnalyserSlot',(120,102,-112),(27,2,27),dark)
  box('AnalyserSignal',(146,76,-112),(2,8,37),amber)
  box('ReceivingDock',(75,55,60),(18,110,22),dark)
  box('ReceivingPad',(75,111,60),(18,4,22),metal)
  box('DockLight',(85,88,60),(2,7,16),amber)
  for i in range(3):box('ResultBar_%d'%i,(147,112+i*9,-112),(2,4,25-i*6),amber)
  # Orient the approved model's forward (-local Y) toward the analyser.
  c=UsdGeom.XformCache(Usd.TimeCode(start));station_m=c.GetLocalToWorldTransform(station);lab_m=c.GetLocalToWorldTransform(lab)
  for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
   if (station_m.TransformDir(axis)-axis).GetLength()>1e-5:raise RuntimeError('Unexpected robot station orientation.')
  forward=c.GetLocalToWorldTransform(rig).TransformDir(Gf.Vec3d(0,-1,0));toward=lab_m.TransformDir(Gf.Vec3d(0,0,-1));scientists=lab_m.TransformDir(Gf.Vec3d(-1,0,0))
  angle=lambda v:math.degrees(math.atan2(v[0],v[2]))
  current=float(yaw.Get(Usd.TimeCode(start)));walk_yaw=current+angle(toward)-angle(forward);present_yaw=current+angle(scientists)-angle(forward)
  # Animated moving root and joint pivots create short alternating steps.
  footpaths=[BODY+'/Left_anti_slip_sole',BODY+'/Right_anti_slip_sole']
  feet=[need(s,p) for p in footpaths]
  for t in times:
   p=(t-start)/(end-start);distance=smooth((p-.34)/.15);walk=math.sin(math.pi*distance)**.5 if 0<distance<1 else 0.
   phase=2*math.pi*distance*1.35
   for side,lower,attr,base in legs:
    hip=side*16*math.sin(phase)*walk;knee=16*max(0.,side*math.sin(phase))*walk
    action=pivot((side*.105,-.004,.565),knee) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.102,0,.95),hip),Usd.TimeCode(t))
   gesture= smooth((p-.24)/.08)*(1-smooth((p-.52)/.04));present=smooth((p-.72)/.07)*(1-smooth((p-.91)/.04))
   for side,lower,attr,base in arms:
    lift=(-40 if side==1 else -10)*gesture+(-27 if side==1 else -12)*present+side*9*math.sin(phase)*walk
    bend=(12*gesture+10*present) if side==1 else 4*present
    action=pivot((side*.267,-.008,1.205),bend) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.203,0,1.438),lift),Usd.TimeCode(t))
   turn=smooth((p-.70)/.10);yaw.Set(float(walk_yaw+(present_yaw-walk_yaw)*turn),Usd.TimeCode(t))
   lab_world=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(lab)
   target=lab_world.Transform(Gf.Vec3d(130,0,65-110*distance))
   st=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(station).ExtractTranslation()
   move.Set(type(move.Get(t))(*(target-st)),Usd.TimeCode(t))
   # Ground the lowest foot after joint motion; measure actual sole geometry.
   bc=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'])
   lowest=min(bc.ComputeWorldBound(f).ComputeAlignedRange().GetMin()[1] for f in feet)
   local=move.Get(Usd.TimeCode(t));move.Set(type(local)(local[0],local[1]+target[1]-lowest,local[2]),Usd.TimeCode(t))
  vial_pos=vial.GetAttribute('xformOp:translate');vial_vis=UsdGeom.Imageable(vial).GetVisibilityAttr();fill=need(s,OLD+'/SampleVial/Water');fill_sc=fill.GetAttribute('xformOp:scale');fill_tr=fill.GetAttribute('xformOp:translate')
  cable=UsdGeom.BasisCurves.Define(s,MARK+'/TransferGuide');cable.CreateTypeAttr('linear');cable.CreateCurveVertexCountsAttr(Vt.IntArray([2]));cable.CreateWidthsAttr(Vt.FloatArray([1.5]));cable.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(cable.GetPrim()).Bind(metal);cv=UsdGeom.Imageable(cable).GetVisibilityAttr();cv.Set('invisible')
  for t in times:
   p=(t-start)/(end-start);c=UsdGeom.XformCache(Usd.TimeCode(t));lm=c.GetLocalToWorldTransform(lab)
   port=c.GetLocalToWorldTransform(craft).Transform(Gf.Vec3d(-105,35,0));dock=lm.Transform(Gf.Vec3d(75,128,60));analyser=lm.Transform(Gf.Vec3d(120,118,-112))
   hand=c.GetLocalToWorldTransform(wrist).ExtractTranslation()+Gf.Vec3d(0,-14,0)
   q=smooth((p-.08)/.15);pos=port*(1-q)+dock*q
   q=smooth((p-.26)/.06);pos=pos*(1-q)+hand*q
   q=smooth((p-.50)/.05);pos=pos*(1-q)+analyser*q
   vial_pos.Set(pos,Usd.TimeCode(t));vial_vis.Set('inherited' if p>=.08 else 'invisible',Usd.TimeCode(t))
   fill_sc.Set(Gf.Vec3f(1,1,1),Usd.TimeCode(t));fill_tr.Set(Gf.Vec3d(0,0,0),Usd.TimeCode(t))
   cable.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*port),Gf.Vec3f(*dock)]),Usd.TimeCode(t));cv.Set('inherited' if .08<=p<=.23 else 'invisible',Usd.TimeCode(t))
   pulse=(.5+.5*math.sin(2*math.pi*(p-.55)*12)) if .55<=p<=.75 else (.65 if p>.75 else .1)
   glow.GetInput('emissiveColor').Set(Gf.Vec3f(.65*pulse,.21*pulse,.015*pulse),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_times or [wa.Get(t) for t in water_times]!=water_before:raise RuntimeError('The water animation changed unexpectedly.')
  root.GetPrim().SetCustomDataByKey('description','Illustrative sample transfer and analysis; no live readings or fluid simulation.')
  print('Robot lab sample assistant is ready. The scene has not been saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore scene changes; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
