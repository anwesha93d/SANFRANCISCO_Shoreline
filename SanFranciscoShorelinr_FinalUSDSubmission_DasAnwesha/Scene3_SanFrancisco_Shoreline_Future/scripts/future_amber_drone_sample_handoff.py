"""Warm robot/drone lighting and coordinate a water-sample handoff.

Run once in the open Future scene, after the previous flight script, while
playback is paused. The sample and flight are visual storytelling, not a
sensor or fluid simulation. Does not save or change ocean projection values.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Amber_Drone_Sample_Handoff_20261128'
PREV='/Future_Robot_Flight_And_Lights_20261128'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
WRIST=BODY+'/Right_wrist_actuator'
WATER='/World/Water'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
MANTA='/Future_Visible_Manta_Research_Robot_20261128/Craft'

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
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The amber sample-handoff update is already present.')
 if not stage.GetPrimAtPath(PREV):raise RuntimeError('Run the previous future_robot_flight_and_drone_lights.py script first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 water=_need(stage,WATER);station=_need(stage,STATION);rig=_need(stage,RIG);wrist=_need(stage,WRIST);drone=_need(stage,DRONE)
 wa=water.GetAttribute('xformOp:translate');move=rig.GetAttribute('xformOp:translate');da=drone.GetAttribute('xformOp:translate')
 wk=wa.GetTimeSamples() if wa else [];rk=move.GetTimeSamples() if move else [];dk=da.GetTimeSamples() if da else []
 if len(wk)<2 or len(rk)<10 or len(dk)<10:raise RuntimeError('The existing flight and water animations were not found.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('Expected a nonempty, linear timeline.')
 times=sorted(set([start,end]+list(rk)+list(dk)+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*p for p in (.18,.42,.46,.50,.56,.60,.61,.83,.96)]))
 water_before=[wa.Get(t) for t in wk];drone_before=[da.Get(t) for t in dk]
 # Capture existing flight poses before adding overrides. The station has only
 # world translation in the established scene, so its local and world axes
 # coincide. The wrist offsets include the existing authored arm gestures.
 plans=[]
 for t in times:
  c=UsdGeom.XformCache(Usd.TimeCode(t));sm=c.GetLocalToWorldTransform(station)
  for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
   if (sm.TransformDir(axis)-axis).GetLength()>1.e-5:raise RuntimeError('The robot platform orientation changed; inspect it before continuing.')
  sp=sm.ExtractTranslation();r=Gf.Vec3d(move.Get(t));wp=c.GetLocalToWorldTransform(wrist).ExtractTranslation();target=c.GetLocalToWorldTransform(drone).Transform(Gf.Vec3d(0,34,0))
  off=wp-(sp+r);plans.append((t,sp,r,off,target))
 # Authored water height is only used for validations; no water edits occur.
 surface_box=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
 if surface_box.IsEmpty():raise RuntimeError('Cannot measure the water surface.')
 parent_matrix=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(drone.GetParent())
 if (parent_matrix.TransformDir(Gf.Vec3d(0,0,1))-Gf.Vec3d(0,0,1)).GetLength()>1.e-5:raise RuntimeError('The drone parent orientation differs from the expected scene.')
 original_drone={t:da.Get(Usd.TimeCode(t)) for t in times}
 surface0=float(surface_box.GetMax()[1]);base_y=float(wa.Get(start)[1]);before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  def shader(path):
   p=_need(stage,path);s=UsdShade.Shader(p)
   if not s:raise RuntimeError('Required light shader is missing: '+path)
   return s
  jet=shader(PREV+'/RobotThrusters/Surface');drone_shader=shader(PREV+'/DroneStatus/Surface');lab=shader(PREV+'/LabReceive/Surface')
  jet.GetInput('diffuseColor').Set(Gf.Vec3f(1.,.36,.04))
  for t in times:
   p=(t-start)/(end-start);f=.65+.35*math.sin(2*math.pi*p*9)**2
   jet.GetInput('emissiveColor').Set(Gf.Vec3f(.75*f,.22*f,.018*f),Usd.TimeCode(t))
   # Amber in flight, deeper orange during descent, warm gold when sampling.
   color=Gf.Vec3f(1.,.26,.025) if .32<=p<.45 or .90<=p<.97 else (Gf.Vec3f(1.,.68,.16) if .45<=p<.62 else Gf.Vec3f(1.,.46,.045))
   strength=.45+.30*math.sin(2*math.pi*p*5)**2
   drone_shader.GetInput('diffuseColor').Set(color,Usd.TimeCode(t));drone_shader.GetInput('emissiveColor').Set(color*strength,Usd.TimeCode(t))
   pulse=(.5+.5*math.sin(2*math.pi*(p-.56)*12)) if .56<=p<=.75 else 0.
   lab.GetInput('emissiveColor').Set(Gf.Vec3f(.05+.55*pulse,.02+.18*pulse,.005+.02*pulse),Usd.TimeCode(t))
  # Existing robot visor and its coordinated chest signal are localized
  # materials, so this does not recolor the water, displays, or lab graphics.
  for path in (RIG+'/Asset/_materials/Low_intensity_cyan_indicator/Principled_BSDF',STATION+'/RobotTelemetry_20261128/Pulse_Material/Surface'):
   p=stage.GetPrimAtPath(path)
   if p:
    sh=UsdShade.Shader(p);diff=sh.GetInput('diffuseColor');em=sh.GetInput('emissiveColor')
    if diff:diff.Set(Gf.Vec3f(.85,.32,.035))
    if em:
     ts=em.GetAttr().GetTimeSamples()
     if ts:
      for t in ts:
       c=em.Get(Usd.TimeCode(t));intensity=max(.03,min(1.,max(float(x) for x in c)));em.Set(Gf.Vec3f(.8*intensity,.23*intensity,.015*intensity),Usd.TimeCode(t))
     else:em.Set(Gf.Vec3f(.48,.14,.01))
  # Suppress both prior decorative scan circles and the old independent probe.
  for path in (PREV+'/WaterScan',PREV+'/Hand_Probe',MANTA+'/ScanPulse'):
   p=stage.GetPrimAtPath(path)
   if p:
    v=UsdGeom.Imageable(p).GetVisibilityAttr();v.Set('invisible')
    for t in v.GetTimeSamples():v.Set('invisible',Usd.TimeCode(t))
  # Move the robot beside the drone's sample port, keeping the humanoid clear
  # of the rotors. A visible retrieval cable bridges the small offset.
  for t,sp,old,offset,target in plans:
   p=(t-start)/(end-start)
   # Reposition only the mid-flight landing area to keep the handoff in the
   # current camera; takeoff, height, and final docking remain unchanged.
   drone_shift=450*_smooth((p-.16)/.16)*(1-_smooth((p-.65)/.18))
   old_drone=original_drone[t]
   da.Set(type(old_drone)(old_drone[0],old_drone[1],old_drone[2]+drone_shift),Usd.TimeCode(t))
   target=target+Gf.Vec3d(0,0,drone_shift)
   alpha=_smooth((p-.18)/.24)*(1-_smooth((p-.61)/.22))
   desired_x=target[0]+150.-sp[0]-offset[0];desired_z=target[2]-sp[2]-offset[2]
   move.Set(type(move.Get(t))(old[0]+alpha*(desired_x-old[0]),old[1],old[2]+alpha*(desired_z-old[2])),Usd.TimeCode(t))
  def material(name,color,emission=0.,opacity=1.,rough=.3):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);s=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');s.CreateIdAttr('UsdPreviewSurface')
   s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(x*emission for x in color)));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);s.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m
  shell=material('VialShell',(.80,.79,.72),.03,.38);liquid=material('WaterSample',(.36,.47,.47),.01,.8);gold=material('VialAmber',(.93,.43,.06),.20,1.);dark=material('ClawCable',(.16,.17,.16),0.,1.)
  vial=UsdGeom.Xform.Define(stage,MARK+'/SampleVial');vial_pos=vial.AddTranslateOp();vial_vis=UsdGeom.Imageable(vial).GetVisibilityAttr();vial_vis.Set('invisible')
  def cylinder(name,r,h,pos,mat):
   obj=UsdGeom.Cylinder.Define(stage,name);obj.CreateAxisAttr('Y');obj.CreateRadiusAttr(r);obj.CreateHeightAttr(h);obj.AddTranslateOp().Set(Gf.Vec3d(*pos));UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(mat);return obj
  cylinder(MARK+'/SampleVial/Glass',9,25,(0,0,0),shell);cylinder(MARK+'/SampleVial/Cap',9.5,4,(0,14,0),gold);cylinder(MARK+'/SampleVial/Base',9.5,3,(0,-13,0),gold)
  liquid_x=UsdGeom.Xform.Define(stage,MARK+'/SampleVial/Water');liquid_tr=liquid_x.AddTranslateOp();liquid_sc=liquid_x.AddScaleOp();cylinder(MARK+'/SampleVial/Water/VisibleContents',6.5,14,(0,0,0),liquid)
  # The cable is visible only during the transfer, and is anchored at the
  # actual animated wrist and sample vial, not a separate water graphic.
  cable=UsdGeom.BasisCurves.Define(stage,MARK+'/RetrievalCable');cable.CreateTypeAttr('linear');cable.CreateWrapAttr('nonperiodic');cable.CreateCurveVertexCountsAttr(Vt.IntArray([2]));cable.CreateWidthsAttr(Vt.FloatArray([2.]));cable.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(cable.GetPrim()).Bind(dark);cable_vis=UsdGeom.Imageable(cable).GetVisibilityAttr();cable_vis.Set('invisible')
  for t in times:
   p=(t-start)/(end-start);c=UsdGeom.XformCache(Usd.TimeCode(t));w=c.GetLocalToWorldTransform(wrist).ExtractTranslation();d=c.GetLocalToWorldTransform(drone).Transform(Gf.Vec3d(0,38,0))
   # Sample remains with the drone while it fills, then follows the wrist on
   # the return trip; the cable bridges the gap while avoiding the rotors.
   carry=_smooth((p-.52)/.06);hand=w+Gf.Vec3d(0,-18,0);v=Gf.Vec3d(*(d[i]+(hand[i]-d[i])*carry for i in range(3)))
   vial_pos.Set(v,Usd.TimeCode(t));vial_vis.Set('inherited' if p>=.46 else 'invisible',Usd.TimeCode(t))
   fill=_smooth((p-.46)/.06);liquid_sc.Set(Gf.Vec3f(1,max(.001,fill),1),Usd.TimeCode(t));liquid_tr.Set(Gf.Vec3d(0,-7+7*fill,0),Usd.TimeCode(t))
   cable.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*w),Gf.Vec3f(v[0],v[1]+16,v[2])]),Usd.TimeCode(t));cable_vis.Set('inherited' if .46<=p<=.96 else 'invisible',Usd.TimeCode(t))
  if wa.GetTimeSamples()!=wk or [wa.Get(t) for t in wk]!=water_before:raise RuntimeError('The ocean animation changed unexpectedly.')
  if any(abs(da.Get(t)[0]-v[0])>1e-5 or abs(da.Get(t)[1]-v[1])>1e-5 for t,v in zip(dk,drone_before)):raise RuntimeError('The drone flight height or X position changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Illustrative robot retrieves a filled vial from the floating survey drone; no real sampling or fluid physics.')
  print('Amber robot and drone lights, plus the drone-to-robot sample handoff, are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the scene.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
