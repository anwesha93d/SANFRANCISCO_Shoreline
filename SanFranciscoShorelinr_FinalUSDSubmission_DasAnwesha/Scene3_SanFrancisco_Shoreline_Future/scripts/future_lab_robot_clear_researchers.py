"""Move the existing lab robot clear of the researchers and animate lab work.

Run once with playback paused after the lab-work/aerial-patrol update. The
amber display is illustrative; no data, water or camera settings are changed.
This script does not save the open scene.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Lab_Robot_Clear_Researchers_20261129'
PREV='/Future_Lab_Robot_And_Aerial_Patrol_20261129'
LAB='/Separate_Scientist_Podium_20261126'
STATION='/Future_Humanoid_Research_Station_20261128'
RIG=STATION+'/Robot'
BODY=RIG+'/Asset/Waterfront_Research_Robot_V2'
WATER='/World/Water'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def pivot(point,axis,angle):
 v=Gf.Vec3d(*point)
 return Gf.Matrix4d(1).SetTranslate(-v)*Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d(*axis),float(angle)))*Gf.Matrix4d(1).SetTranslate(v)

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The clear-view lab robot update is already present.')
 if not stage.GetPrimAtPath(PREV):raise RuntimeError('Apply the lab-work and aerial-patrol update first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 station,rig,body,lab,water=[need(stage,p) for p in (STATION,RIG,BODY,LAB,WATER)]
 deck=need(stage,LAB+'/Deck/Platform');need(stage,LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase')
 move=rig.GetAttribute('xformOp:translate');yaw=rig.GetAttribute('xformOp:rotateY');wa=water.GetAttribute('xformOp:translate')
 if not all((move,yaw,wa)) or len(move.GetTimeSamples())<10 or len(wa.GetTimeSamples())<2:raise RuntimeError('The existing robot or water animation is missing.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys]
 times=sorted(set([start,end]+move.GetTimeSamples()+water_keys+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*v for v in (.12,.40,.42,.72,.78,.93)]))
 cache=UsdGeom.XformCache(Usd.TimeCode(start));sm=cache.GetLocalToWorldTransform(station)
 for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)):
  if (sm.TransformDir(axis)-axis).GetLength()>1e-5:raise RuntimeError('The robot station has an unexpected orientation.')
 legs=[];arms=[];heads=[]
 for part in body.GetChildren():
  n=part.GetName();side=1 if n.startswith('Right_') else -1 if n.startswith('Left_') else 0
  leg=part.GetAttribute('xformOp:transform:flightPose');gesture=part.GetAttribute('xformOp:transform:researchGesture')
  if side and leg and leg.GetTimeSamples():legs.append((side,any(x in n for x in ('shin_','ankle_','foot_','sole','toe_')),leg,leg.Get(leg.GetTimeSamples()[0])))
  if n in ('Head_helmet_shell','Helmet_crown_trim','Full_black_sensor_visor','Forward_sensor_band','Left_temple_pivot','Left_temple_cap','Right_temple_pivot','Right_temple_cap') and gesture and gesture.GetTimeSamples():heads.append((gesture,gesture.Get(gesture.GetTimeSamples()[0])))
  elif side and gesture and gesture.GetTimeSamples():arms.append((side,any(x in n for x in ('forearm_','wrist_','palm','finger_','thumb','arm_indicator')),gesture,gesture.Get(gesture.GetTimeSamples()[0])))
 if len(legs)<16 or len(arms)<20 or len(heads)<4:raise RuntimeError('The expected articulated robot parts are missing.')
 feet=[need(stage,BODY+'/'+n) for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 # Existing final orientation already faces the lab console and researchers.
 facing=float(yaw.Get(Usd.TimeCode(end)))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  H=LAB+'/Robot_Work_Hologram_20261129'
  if stage.GetPrimAtPath(H):raise RuntimeError('The robot work hologram already exists.')
  UsdGeom.Xform.Define(stage,H)
  mat=UsdShade.Material.Define(stage,MARK+'/AmberHologram');sh=UsdShade.Shader.Define(stage,MARK+'/AmberHologram/Surface');sh.CreateIdAttr('UsdPreviewSurface')
  sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.94,.40,.05));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.15,.045,.003));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.4);mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
  def curves(name,lines,width):
   p=UsdGeom.BasisCurves.Define(stage,H+'/'+name);p.CreateTypeAttr('linear');p.CreateCurveVertexCountsAttr(Vt.IntArray([len(line) for line in lines]));p.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for line in lines for v in line]));p.CreateWidthsAttr(Vt.FloatArray([width]));p.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat);return p
  # A small open-frame display alongside the analyser, separated from the
  # existing globe and from both researchers' sight lines.
  curves('Frame',[[(113,130,-82),(113,173,-82),(113,173,-37),(113,130,-37),(113,130,-82)]],1.3)
  curves('Bars',[[(114,135,-75),(114,148,-75)],[(114,135,-67),(114,154,-67)],[(114,135,-59),(114,150,-59)],[(114,135,-51),(114,163,-51)]],2.)
  scan=UsdGeom.Xform.Define(stage,H+'/ScanLine');scan_move=scan.AddTranslateOp();curves('ScanLine/Line',[[(115,135,-79),(115,135,-40)]],1.5)
  for t in times:
   p=(t-start)/(end-start);distance=smooth((p-.12)/.28);walk=(math.sin(math.pi*distance)**.5) if 0<distance<1 else 0.;phase=2*math.pi*distance*.70
   for side,lower,attr,base in legs:
    hip=side*12*math.sin(phase)*walk;knee=12*max(0.,side*math.sin(phase))*walk
    action=pivot((side*.105,-.004,.565),(1,0,0),knee) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.102,0,.95),(1,0,0),hip),Usd.TimeCode(t))
   work=smooth((p-.40)/.07)*(1-smooth((p-.72)/.07));present=smooth((p-.76)/.06)*(1-smooth((p-.92)/.05));pulse=math.sin(2*math.pi*(p-.43)*10)
   for side,lower,attr,base in arms:
    lift=side*8*math.sin(phase)*walk+((-48+5*pulse)*work-28*present if side==1 else -12*work-16*present)
    bend=(14*work+12*present) if side==1 else 5*(work+present)
    action=pivot((side*.267,-.008,1.205),(1,0,0),bend) if lower else Gf.Matrix4d(1)
    attr.Set(base*action*pivot((side*.203,0,1.438),(1,0,0),lift),Usd.TimeCode(t))
   for attr,base in heads:
    attr.Set(base*pivot((0,0,1.59),(0,0,1),4*math.sin(2*math.pi*p*3)*work-8*present),Usd.TimeCode(t))
   yaw.Set(facing,Usd.TimeCode(t))
   c=UsdGeom.XformCache(Usd.TimeCode(t));lm=c.GetLocalToWorldTransform(lab);st=c.GetLocalToWorldTransform(station).ExtractTranslation()
   target=lm.Transform(Gf.Vec3d(185-40*distance,0,-190));local=target-st;move.Set(type(move.Get(t))(*local),Usd.TimeCode(t))
   bounds=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']);low=min(bounds.ComputeWorldBound(f).ComputeAlignedRange().GetMin()[1] for f in feet)
   v=move.Get(t);move.Set(type(v)(v[0],v[1]+target[1]-low,v[2]),Usd.TimeCode(t))
   scan_move.Set(Gf.Vec3d(0,15*(.5+.5*math.sin(2*math.pi*p*8)),0),Usd.TimeCode(t))
   light=.12+.16*(.5+.5*math.sin(2*math.pi*p*8))*work
   sh.GetInput('emissiveColor').Set(Gf.Vec3f(light,.32*light,.025*light),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values:raise RuntimeError('The water animation changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Lab robot works alongside an illustrative hologram; no live data is implied.')
  print('The lab robot has been repositioned and animated. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
