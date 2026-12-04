"""Add illustrative bridge water monitoring and a floodable access landing.

The 50/70 cm warning triggers are scene-only assumptions, not verified safety
limits. Water is the existing authored timeline, not a real-time sensor feed.
The fixed bridge and all existing animation remain unchanged. No USD is saved.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
ROAD=BRIDGE.AppendChild('road')
WATER=Sdf.Path('/World/Water')
PIERS=[Sdf.Path('/Concept_GoldenGate_LeverLift/BridgeGrounding/FixedPier_%02d'%i) for i in (2,3)]
ROOT=Sdf.Path('/Bridge_Water_Monitor_And_Access_20261126')
CAM=ROOT.AppendChild('Bridge_Response_Camera')
DETAIL_CAM=ROOT.AppendChild('Bridge_Access_Detail_Camera')

FONT={
 'A':[(0,0),(.5,1),(1,0),None,(.2,.42),(.8,.42)],'C':[(.9,.9),(.7,1),(.2,1),(0,.75),(0,.25),(.2,0),(.7,0),(.9,.1)],
 'D':[(0,0),(0,1),(.65,1),(1,.8),(1,.2),(.65,0),(0,0)],'E':[(.9,1),(0,1),(0,0),(.9,0),None,(0,.5),(.7,.5)],
 'I':[(.15,1),(.85,1),None,(.5,1),(.5,0),None,(.15,0),(.85,0)],'L':[(0,1),(0,0),(.9,0)],
 'N':[(0,0),(0,1),(1,0),(1,1)],'O':[(.2,0),(.8,0),(1,.2),(1,.8),(.8,1),(.2,1),(0,.8),(0,.2),(.2,0)],
 'P':[(0,0),(0,1),(.7,1),(.9,.8),(.7,.55),(0,.55)],'R':[(0,0),(0,1),(.7,1),(.9,.8),(.7,.55),(0,.55),None,(.45,.55),(1,0)],
 'S':[(.9,.9),(.7,1),(.2,1),(0,.8),(.2,.55),(.8,.45),(1,.2),(.8,0),(.2,0),(0,.1)],
 'T':[(0,1),(1,1),None,(.5,1),(.5,0)],'U':[(0,1),(0,.2),(.2,0),(.8,0),(1,.2),(1,1)],
 'W':[(0,1),(.2,0),(.5,.5),(.8,0),(1,1)],'0':[(.2,0),(.8,0),(1,.2),(1,.8),(.8,1),(.2,1),(0,.8),(0,.2),(.2,0)],
 '2':[(0,.8),(.2,1),(.8,1),(1,.8),(1,.65),(0,0),(1,0)],'3':[(0,1),(1,1),(.55,.55),(1,.4),(1,.15),(.8,0),(.1,0)]}

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element missing: '+str(path))
 return p
def bounds(s,path,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(req(s,path)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b
def mat(s,path,color,em=(0,0,0)):
 m=UsdShade.Material.Define(s,path);sh=UsdShade.Shader.Define(s,path.AppendChild('Surface'));sh.CreateIdAttr('UsdPreviewSurface')
 for n,v in (('diffuseColor',color),('emissiveColor',em)):sh.CreateInput(n,Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*v))
 sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.48);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
def cube(s,path,pos,size,material):
 c=UsdGeom.Cube.Define(s,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
def curve(s,path,lines,material,width=1.5):
 c=UsdGeom.BasisCurves.Define(s,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(l) for l in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for l in lines for p in l]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
def text(s,path,value,x,y,h,material):
 lines=[]
 for i,ch in enumerate(value):
  if ch==' ':continue
  if ch not in FONT:raise RuntimeError('Unsupported sign letter: '+ch)
  line=[]
  for pt in FONT[ch]+[None]:
   if pt is None:
    if len(line)>1:lines.append(line)
    line=[]
   else:line.append((x+i*h*.8+pt[0]*h*.6,y+pt[1]*h,3))
 if lines:curve(s,path,lines,material,max(.8,h*.095))
def crossed(samples,threshold):
 for (ta,a),(tb,b) in zip(samples,samples[1:]):
  if a<=threshold<=b and b>a:return ta+(tb-ta)*(threshold-a)/(b-a)
 return None
def visibility_states(geom,begin,end,caution,closed,active):
 a=UsdGeom.Imageable(geom.GetPrim()).CreateVisibilityAttr();a.Set('inherited' if active=='OPEN' else 'invisible')
 events=[(begin,'OPEN'),(caution,'CAUTION'),(closed,'CLOSED'),(end,'CLOSED')]
 for t,state in events:a.Set('inherited' if state==active else 'invisible',Usd.TimeCode(t))
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(ROOT):raise RuntimeError('The bridge response is already present.')
 for p in (BRIDGE,ROAD,WATER)+tuple(PIERS):req(s,p)
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 water=req(s,WATER).GetAttribute('xformOp:translate');bt=req(s,BRIDGE).GetAttribute('xformOp:translate');start=float(s.GetStartTimeCode());end=float(s.GetEndTimeCode())
 if not water or not bt or not water.GetTimeSamples() or end<=start:raise RuntimeError('Required water or bridge animation is unavailable.')
 times=sorted(set([start,end]+[float(t) for t in water.GetTimeSamples() if start<=t<=end]));w0=float(bounds(s,WATER,start).GetMax()[1]);samples=[(t,float(bounds(s,WATER,t).GetMax()[1])-w0) for t in times]
 if any(not math.isfinite(v) or v<-.1 or v>150 for _,v in samples) or any(samples[i+1][1]<samples[i][1]-.01 for i in range(len(samples)-1)):raise RuntimeError('Unexpected water-rise scenario.')
 caution=crossed(samples,50.);closed=crossed(samples,70.)
 if caution is None or closed is None or closed<=caution:raise RuntimeError('Scenario does not reach the illustrative warning levels.')
 # Keep the existing bridge fixed; never edit bridge geometry or keys.
 base=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(req(s,BRIDGE))
 for t in times:
  b=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(req(s,BRIDGE))
  if any(abs(b[i][j]-base[i][j])>1e-5 for i in range(4) for j in range(4)):raise RuntimeError('Bridge is not fixed at frame '+str(t))
 road=bounds(s,ROAD,start);lo,hi=road.GetMin(),road.GetMax();width=float(hi[0]-lo[0]);cx=float((hi[0]+lo[0])/2);zend=float(hi[2]);road_y=float(hi[1]);low_y=w0+70.;zbridge=zend-12.;zlow=zend+850.
 if not (20.<width<500 and 50.<road_y-low_y<200 and zlow<bounds(s,WATER,start).GetMax()[2]-250):raise RuntimeError('Bridge end or water extent differs from expected.')
 piers=[bounds(s,p,start) for p in PIERS];before=layer.ExportToString()
 try:
  UsdGeom.Xform.Define(s,ROOT);looks=ROOT.AppendChild('Looks');UsdGeom.Scope.Define(s,looks)
  dark,_=mat(s,looks.AppendChild('Housing'),(.03,.055,.07));metal,_=mat(s,looks.AppendChild('Road'),(.19,.23,.25));track,_=mat(s,looks.AppendChild('Track'),(.18,.23,.24));white,_=mat(s,looks.AppendChild('Text'),(.77,.85,.86),(.09,.12,.12));gold,_=mat(s,looks.AppendChild('Baseline'),(.97,.63,.12),(.20,.07,.01));cyan,water_shader=mat(s,looks.AppendChild('WaterSensor'),(.04,.67,.76),(.01,.27,.33));signal,signal_shader=mat(s,looks.AppendChild('AccessWarning'),(.04,.60,.68),(.01,.18,.22))
  # Two fixed housings at existing bridge piers: reference and moving float.
  for i,pier in enumerate(piers):
   center=pier.GetMidpoint();px=float(pier.GetMax()[0])+10.;pz=float(center[2]);node=UsdGeom.Xform.Define(s,ROOT.AppendChild('PierSensor_%d'%i));node.AddTranslateOp().Set(Gf.Vec3d(px,0,pz))
   cube(s,node.GetPath().AppendChild('FixedPost'),(0,w0+80,0),(6,200,6),dark)
   cube(s,node.GetPath().AppendChild('Baseline2030'),(1,w0+3,0),(10,4,55),gold)
   cube(s,node.GetPath().AppendChild('SensorHead'),(0,w0+187,0),(16,14,26),dark)
   cube(s,node.GetPath().AppendChild('SensorGlow'),(9,w0+187,0),(3,7,17),cyan)
   moving=UsdGeom.Sphere.Define(s,node.GetPath().AppendChild('WaterlineFloat'));moving.CreateRadiusAttr(9);tr=moving.AddTranslateOp();tr.Set(Gf.Vec3d(9,w0,0));UsdShade.MaterialBindingAPI.Apply(moving.GetPrim()).Bind(cyan)
   for t,rise in samples:tr.Set(Gf.Vec3d(9,w0+rise,0),Usd.TimeCode(t))
   # Label faces the scene's camera side (+X).
   label=UsdGeom.Xform.Define(s,node.GetPath().AppendChild('Label'));label.AddTranslateOp().Set(Gf.Vec3d(9,w0+8,-25));label.AddRotateYOp().Set(90.)
   text(s,label.GetPath().AppendChild('Year'),'2030',0,0,9,gold)
  for t,rise in samples:
   f=max(0.,min(1.,rise/150.));water_shader.GetInput('diffuseColor').Set(Gf.Vec3f(.04+.9*f,.67-.27*f,.76-.64*f),Usd.TimeCode(t));water_shader.GetInput('emissiveColor').Set(Gf.Vec3f(.01+.16*f,.27-.16*f,.33-.29*f),Usd.TimeCode(t))
  # A conceptual low access landing joins the actual end of the bridge deck.
  ramp=UsdGeom.Mesh.Define(s,ROOT.AppendChild('SlopedApproach'));points=[(cx-width/2,low_y,zlow),(cx+width/2,low_y,zlow),(cx+width/2,road_y,zbridge),(cx-width/2,road_y,zbridge)]
  ramp.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in points]));ramp.CreateFaceVertexCountsAttr(Vt.IntArray([4]));ramp.CreateFaceVertexIndicesAttr(Vt.IntArray([0,1,2,3]));ramp.CreateSubdivisionSchemeAttr('none');ramp.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(ramp.GetPrim()).Bind(metal)
  cube(s,ROOT.AppendChild('LowLanding'),(cx,low_y-5,zlow+80),(width,10,160),metal)
  for side in (-1,1):
   x=cx+side*(width/2-2);curve(s,ROOT.AppendChild('ApproachEdge_'+('L' if side<0 else 'R')),[[(x,low_y+1,zlow+160),(x,low_y+1,zlow),(x,road_y+1,zbridge)]],gold,2.)
  # A pole-mounted status sign is deliberately labeled as a scenario.
  sign=UsdGeom.Xform.Define(s,ROOT.AppendChild('AccessSign'));sign.AddTranslateOp().Set(Gf.Vec3d(cx+width/2+22,low_y,zlow+95));sign.AddRotateYOp().Set(90.)
  cube(s,sign.GetPath().AppendChild('Post'),(0,65,-2),(5,130,5),dark)
  cube(s,sign.GetPath().AppendChild('Panel'),(0,140,0),(140,120,5),dark)
  text(s,sign.GetPath().AppendChild('Title'),'ACCESS',-50,172,14,white)
  text(s,sign.GetPath().AppendChild('WaterLabel'),'WATER',-55,119,10,white)
  text(s,sign.GetPath().AppendChild('Scenario'),'SCENARIO',-47,87,11,white)
  cube(s,sign.GetPath().AppendChild('WaterTrack'),(0,108,3),(112,5,1),track)
  bar=cube(s,sign.GetPath().AppendChild('WaterProgress'),(-56,108,4),(0.1,3,1),cyan);bartr=bar.GetPrim().GetAttribute('xformOp:translate');barsc=bar.GetPrim().GetAttribute('xformOp:scale')
  for t,rise in samples:
   length=max(.1,112.*rise/150.);bartr.Set(Gf.Vec3d(-56+length/2,108,4),Usd.TimeCode(t));barsc.Set(Gf.Vec3f(length,3,1),Usd.TimeCode(t))
  states={}
  for state in ('OPEN','CAUTION','CLOSED'):
   h=14.;size=len(state)*h*.8;g=UsdGeom.Xform.Define(s,sign.GetPath().AppendChild('Status_'+state));text(s,g.GetPath().AppendChild('Letters'),state,-size/2,144,h,signal);visibility_states(g,start,end,caution,closed,state);states[state]=g
  beacon=UsdGeom.Sphere.Define(s,sign.GetPath().AppendChild('WarningBeacon'));beacon.CreateRadiusAttr(8.);beacon.AddTranslateOp().Set(Gf.Vec3d(55,207,0));UsdShade.MaterialBindingAPI.Apply(beacon.GetPrim()).Bind(signal)
  # The arm lowers at the illustrative closure threshold; it is not a live gate.
  pivot=UsdGeom.Xform.Define(s,ROOT.AppendChild('AccessGate'));pivot.AddTranslateOp().Set(Gf.Vec3d(cx-width/2,low_y+55,zlow+30));rotation=pivot.AddRotateZOp();rotation.Set(90.)
  cube(s,pivot.GetPath().AppendChild('Arm'),(width/2,0,0),(width,5,5),gold)
  cube(s,ROOT.AppendChild('GateSupport'),(cx-width/2,low_y+27.5,zlow+30),(8,55,8),dark)
  for t,a in ((start,90.),(max(start,closed-30.),90.),(closed,0.),(end,0.)):rotation.Set(a,Usd.TimeCode(t))
  # Status hue and emissive intensity are localized to the scenario sign.
  dc=signal_shader.GetInput('diffuseColor');em=signal_shader.GetInput('emissiveColor')
  palette={'OPEN':((.04,.60,.68),(.01,.18,.22)),'CAUTION':((1.,.59,.06),(.25,.09,.005)),'CLOSED':((1.,.09,.04),(.28,.012,.005))}
  def set_status(t,state,on=True):
   col,glow=palette[state];dc.Set(Gf.Vec3f(*col),Usd.TimeCode(t));em.Set(Gf.Vec3f(*[x*(1. if on else .35) for x in glow]),Usd.TimeCode(t))
  set_status(start,'OPEN');set_status(max(start,caution-.01),'OPEN');set_status(caution,'CAUTION');set_status(max(caution,closed-.01),'CAUTION');set_status(closed,'CLOSED')
  t=math.ceil(caution/30.)*30.
  while t<end:
   if abs(t-caution)>.05 and abs(t-closed)>.05:set_status(t,'CAUTION' if t<closed else 'CLOSED',int((t-caution)/30.)%2==0)
   t+=30.
  set_status(end,'CLOSED')
  # Dedicated optional view leaves the user's presentation camera untouched.
  def make_camera(path,eye,target):
   camera=UsdGeom.Camera.Define(s,path);camera.AddTransformOp().Set(Gf.Matrix4d(1).SetLookAt(eye,target,Gf.Vec3d(0,1,0)).GetInverse());camera.CreateFocalLengthAttr(32.);camera.CreateHorizontalApertureAttr(36.);camera.CreateVerticalApertureAttr(20.25);camera.CreateClippingRangeAttr(Gf.Vec2f(1.,100000.))
  pz=(float(piers[1].GetMidpoint()[2])+zlow+80.)/2.;make_camera(CAM,Gf.Vec3d(cx+3700.,1100.,pz),Gf.Vec3d(cx,150.,pz))
  make_camera(DETAIL_CAM,Gf.Vec3d(cx+750.,low_y+260.,zlow+70.),Gf.Vec3d(cx,low_y+120.,zlow+80.))
  root=req(s,ROOT);root.SetCustomDataByKey('description','Illustrative access warnings at 50/70 cm of water rise; not verified operational thresholds or a real sensor feed.')
  for t,rise in samples:
   for i in range(len(piers)):
    floatp=req(s,ROOT.AppendPath('PierSensor_%d/WaterlineFloat'%i));height=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(floatp).ExtractTranslation()[1]
    if abs(height-(w0+rise))>.02:raise RuntimeError('Sensor does not track water at frame '+str(t))
  print('Bridge monitoring and scenario access response added. Scene is not saved. Optional camera: '+str(CAM))
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
