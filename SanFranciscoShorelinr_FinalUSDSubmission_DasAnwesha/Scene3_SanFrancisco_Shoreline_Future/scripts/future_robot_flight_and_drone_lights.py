"""Animate the existing humanoid's research flight and the drones' lights.

Run in the existing Future scene with playback paused. This creates an
illustrative, timeline-authored mission, not real flight or fluid simulation.
It does not save the stage or change sea-level data, water, cameras, or fog.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Robot_Flight_And_Lights_20261128'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
RIGHT=BODY+'/Right_wrist_actuator'
WATER='/World/Water'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
MANTA='/Future_Visible_Manta_Research_Robot_20261128/Craft'
LAB='/Separate_Scientist_Podium_20261126/Future_Research_Lab_20261126'

def _need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required existing scene element is missing: '+path)
 return p

def _smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('Robot flight and drone lights have already been added.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up, centimeter future scene.')
 water=_need(stage,WATER);station=_need(stage,STATION);rig=_need(stage,RIG);body=_need(stage,BODY);wrist=_need(stage,RIGHT)
 drone=_need(stage,DRONE);_need(stage,DRONE+'/LightStrip');_need(stage,DRONE+'/ForwardSensor')
 manta=_need(stage,MANTA);_need(stage,MANTA+'/Amber_Beacon');_need(stage,LAB+'/SideConsoleDisplay')
 wa=water.GetAttribute('xformOp:translate');water_keys=wa.GetTimeSamples() if wa else []
 move=rig.GetAttribute('xformOp:translate')
 if not wa or len(water_keys)<2 or not move or move.GetTimeSamples():raise RuntimeError('The water or robot position differs from the expected scene.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty, linear timeline is required.')
 cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);box=cache.ComputeWorldBound(water).ComputeAlignedRange()
 if box.IsEmpty():raise RuntimeError('Cannot measure the nominal ocean surface.')
 water0=float(box.GetMax()[1]);water_base=wa.Get(Usd.TimeCode(start));water_values=[wa.Get(t) for t in water_keys]
 rig0=move.Get();station_move=station.GetAttribute('xformOp:translate')
 if rig0 is None or not station_move:raise RuntimeError('The robot station transform is unavailable.')
 original=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  def mat(name,diffuse,emissive,opacity=1.):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);s=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');s.CreateIdAttr('UsdPreviewSurface')
   s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*diffuse));s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive));s.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.4);m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m,s
  drone_mat,drone_shader=mat('DroneStatus',(.05,.46,.54),(.04,.38,.48))
  manta_mat,manta_shader=mat('MantaStatus',(.8,.38,.06),(.18,.05,.005))
  jet_mat,jet_shader=mat('RobotThrusters',(.04,.5,.65),(.06,.36,.48),.5)
  lab_mat,lab_shader=mat('LabReceive',(.04,.3,.34),(.01,.03,.04))
  scan_mat,scan_shader=mat('WaterScan',(.08,.48,.56),(.015,.20,.23),.5)
  tool_mat,_=mat('SamplingInstrument',(.18,.22,.23),(.01,.02,.02))
  tip_mat,_=mat('SamplingTip',(.95,.5,.05),(.22,.08,.005))
  for path,material in ((DRONE+'/LightStrip',drone_mat),(DRONE+'/ForwardSensor',drone_mat),(MANTA+'/Amber_Beacon',manta_mat)):
   UsdShade.MaterialBindingAPI.Apply(_need(stage,path)).Bind(material)
  def cube(path,pos,size,material):
   c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
  # Model coordinates are in meters, with local Z as up; these fixtures remain
  # attached to the approved model rather than the moving stage floor.
  jet=UsdGeom.Xform.Define(stage,BODY+'/Mission_Thrusters_20261128');jet_vis=UsdGeom.Imageable(jet).GetVisibilityAttr();jet_vis.Set('invisible')
  for i,x in enumerate((-.105,.105)):
   cone=UsdGeom.Cone.Define(stage,BODY+'/Mission_Thrusters_20261128/Foot_%d'%i);cone.CreateAxisAttr('Z');cone.CreateHeightAttr(.30);cone.CreateRadiusAttr(.035);cone.AddTranslateOp().Set(Gf.Vec3d(x,-.05,-.11));cone.AddRotateXOp().Set(180.);UsdShade.MaterialBindingAPI.Apply(cone.GetPrim()).Bind(jet_mat)
  for i,x in enumerate((-.055,.055)):
   cone=UsdGeom.Cone.Define(stage,BODY+'/Mission_Thrusters_20261128/Back_%d'%i);cone.CreateAxisAttr('Z');cone.CreateHeightAttr(.22);cone.CreateRadiusAttr(.022);cone.AddTranslateOp().Set(Gf.Vec3d(x,.145,1.17));cone.AddRotateXOp().Set(180.);UsdShade.MaterialBindingAPI.Apply(cone.GetPrim()).Bind(jet_mat)
  # A compact status beacon on the existing research lab is driven by this
  # mission, separate from the existing sensor data and existing lights.
  beacon=UsdGeom.Sphere.Define(stage,LAB+'/Flying_Robot_Receive_20261128');beacon.CreateRadiusAttr(1);beacon.AddTranslateOp().Set(Gf.Vec3d(92,109,-95));beacon.AddScaleOp().Set(Gf.Vec3f(3,5,5));UsdShade.MaterialBindingAPI.Apply(beacon.GetPrim()).Bind(lab_mat)
  # The visible probe is a telescoping graphic anchored to the animated wrist.
  tool=UsdGeom.Xform.Define(stage,MARK+'/Hand_Probe');tool_pos=tool.AddTranslateOp();tool_vis=UsdGeom.Imageable(tool).GetVisibilityAttr();tool_vis.Set('invisible')
  shaft=cube(MARK+'/Hand_Probe/Shaft',(0,-.5,0),(2,1,2),tool_mat);shaft_ops={x.GetOpName():x for x in shaft.GetOrderedXformOps()};shaft_tr=shaft_ops['xformOp:translate'];shaft_sc=shaft_ops['xformOp:scale']
  tip=UsdGeom.Sphere.Define(stage,MARK+'/Hand_Probe/Tip');tip.CreateRadiusAttr(5);tip_move=tip.AddTranslateOp();UsdShade.MaterialBindingAPI.Apply(tip.GetPrim()).Bind(tip_mat)
  scan=UsdGeom.Xform.Define(stage,MARK+'/WaterScan');scan_move=scan.AddTranslateOp();scan_scale=scan.AddScaleOp();scan_vis=UsdGeom.Imageable(scan).GetVisibilityAttr();scan_vis.Set('invisible')
  lines=[]
  for radius in (35.,55.):lines.append([(radius*math.cos(2*math.pi*i/64),0,radius*math.sin(2*math.pi*i/64)) for i in range(65)])
  curves=UsdGeom.BasisCurves.Define(stage,MARK+'/WaterScan/Rings');curves.CreateTypeAttr('linear');curves.CreateWrapAttr('nonperiodic');curves.CreateCurveVertexCountsAttr(Vt.IntArray([len(l) for l in lines]));curves.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for l in lines for p in l]));curves.CreateWidthsAttr(Vt.FloatArray([1.7]));curves.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(curves.GetPrim()).Bind(scan_mat)
  leg_names=('thigh_structural_frame','thigh_armor_shell','knee_actuator','knee_cap','shin_mechanical_core','shin_front_armor','ankle_actuator','ankle_cap','foot_frame','foot_white_shell','anti_slip_sole','toe_grip')
  lower_names=('shin_mechanical_core','shin_front_armor','ankle_actuator','ankle_cap','foot_frame','foot_white_shell','anti_slip_sole','toe_grip')
  legs=[]
  for prim in body.GetChildren():
   name=prim.GetName();side=1 if name.startswith('Right_') else (-1 if name.startswith('Left_') else 0)
   if not side or not any(x in name for x in leg_names):continue
   xf=UsdGeom.Xformable(prim)
   if any(op.GetAttr().GetTimeSamples() for op in xf.GetOrderedXformOps()):raise RuntimeError('Existing leg animation must be inspected first: '+name)
   original_xf=xf.GetLocalTransformation();xf.ClearXformOpOrder();op=xf.AddTransformOp(opSuffix='flightPose',precision=UsdGeom.XformOp.PrecisionDouble)
   legs.append((side,any(x in name for x in lower_names),original_xf,op))
  if len(legs)<16:raise RuntimeError('The approved humanoid leg parts were not found.')
  def pivot(point,degrees):
   v=Gf.Vec3d(*point);return Gf.Matrix4d(1).SetTranslate(-v)*Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),degrees))*Gf.Matrix4d(1).SetTranslate(v)
  frames=sorted(set([start,end]+[float(x) for x in water_keys]+[start+i*5 for i in range(int((end-start)//5)+1)]))
  # Mission relative to the moving station: lift, travel, hover, sample,
  # rise, return. Local station axes match the world axes in this scene.
  for t in frames:
   p=(t-start)/(end-start)
   if p<.13: travel=0.;up=175*_smooth(p/.13)
   elif p<.30: travel=_smooth((p-.13)/.17);up=175.
   elif p<.42: travel=1.;up=175-175*_smooth((p-.30)/.12)-18*_smooth((p-.30)/.12)
   elif p<.60: travel=1.;up=-18.
   elif p<.72: travel=1.;up=-18+193*_smooth((p-.60)/.12)
   elif p<.87: travel=1-_smooth((p-.72)/.15);up=175.
   elif p<.97: travel=0.;up=175*(1-_smooth((p-.87)/.10))
   else:travel=0.;up=0.
   move.Set(type(rig0)(rig0[0]+220*travel,rig0[1]+up,rig0[2]-250*travel),Usd.TimeCode(t))
   airborne=_smooth(p/.10)*(1-_smooth((p-.87)/.10))
   for side,lower,original_xf,op in legs:
    action=Gf.Matrix4d(1)
    if lower:action=action*pivot((side*.105,-.004,.565),18*airborne)
    action=action*pivot((side*.102,0,.95),-10*airborne)
    op.Set(original_xf*action,Usd.TimeCode(t))
   jet_vis.Set('inherited' if .015<=p<.97 else 'invisible',Usd.TimeCode(t))
   pulse=.65+.35*math.sin(2*math.pi*p*9)**2
   jet_shader.GetInput('emissiveColor').Set(Gf.Vec3f(.04,.28*pulse,.40*pulse),Usd.TimeCode(t))
   # The flying drone's flight/landing phases are retained from its original
   # animation; only its own status materials are changed.
   if .32<=p<.45 or .90<=p<.97:col=Gf.Vec3f(1.,.42,.04) # amber: descent
   elif .45<=p<.62:col=Gf.Vec3f(.75,.92,1.)             # white: sampling
   else:col=Gf.Vec3f(.04,.68,.8)                         # cyan: travel
   bright=.5+.35*math.sin(2*math.pi*p*5)**2
   drone_shader.GetInput('diffuseColor').Set(col,Usd.TimeCode(t));drone_shader.GetInput('emissiveColor').Set(col*bright,Usd.TimeCode(t))
   manta_col=Gf.Vec3f(.45,.85,.9) if .45<=p<=.70 else Gf.Vec3f(1.,.44,.045)
   manta_shader.GetInput('diffuseColor').Set(manta_col,Usd.TimeCode(t));manta_shader.GetInput('emissiveColor').Set(manta_col*(.12+.22*math.sin(2*math.pi*p*4)**2),Usd.TimeCode(t))
   report=(.5+.5*math.sin(2*math.pi*(p-.57)*12)) if .57<=p<=.75 else 0.
   lab_shader.GetInput('emissiveColor').Set(Gf.Vec3f(.01+.03*report,.03+.4*report,.04+.5*report),Usd.TimeCode(t))
  # After the rig flight keys exist, use the actual animated wrist position
  # and water level to keep the telescoping probe visibly attached and aligned.
  surface_base=float(water_base[1]);low=Usd.TimeCode
  for t in frames:
   p=(t-start)/(end-start);active=.38<=p<=.66
   tool_vis.Set('inherited' if active else 'invisible',low(t));scan_vis.Set('inherited' if .29<=p<=.64 else 'invisible',low(t))
   if active:
    wrist_world=UsdGeom.XformCache(low(t)).GetLocalToWorldTransform(wrist).ExtractTranslation();surf=water0+float(wa.Get(low(t))[1])-surface_base
    amount=_smooth((p-.38)/.07)*(1-_smooth((p-.59)/.07));length=25+max(0.,float(wrist_world[1]-surf)-18)*amount
    tool_pos.Set(Gf.Vec3d(wrist_world),low(t));shaft_tr.Set(Gf.Vec3d(0,-length/2,0),low(t));shaft_sc.Set(Gf.Vec3f(2,length,2),low(t));tip_move.Set(Gf.Vec3d(0,-length,0),low(t))
    scan_move.Set(Gf.Vec3d(wrist_world[0],surf+4,wrist_world[2]),low(t))
   else:
    rig_world=UsdGeom.XformCache(low(t)).GetLocalToWorldTransform(rig).ExtractTranslation();surf=water0+float(wa.Get(low(t))[1])-surface_base
    scan_move.Set(Gf.Vec3d(rig_world[0],surf+4,rig_world[2]),low(t))
   q=((p-.29)*5)%1 if .29<=p<=.64 else 0.;scan_scale.Set(Gf.Vec3f(.45+q,1,.45+q),low(t));scan_shader.GetInput('opacity').Set(.42*(1-q) if .29<=p<=.64 else 0.,low(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values:raise RuntimeError('The existing water animation unexpectedly changed.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Illustrative flight, sampling and drone signals; not a real sensor or physics simulation.')
  print('Robot flight, water sampling and drone lights added. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(original):raise RuntimeError('Unable to restore the root layer; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
