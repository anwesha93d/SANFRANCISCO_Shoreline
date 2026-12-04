"""Create a coordinated illustrative flying drone and surface robot.

Open Future stage only; no save. Motion is timeline-authored visualization,
not real sensor data, a flight controller, or fluid dynamics. The previous
simple water drones, if present, are hidden reversibly rather than deleted.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

ROOT='/Future_Aerial_And_Manta_20261128'
OLD='/Future_Research_Drones_20261128'
WATER='/World/Water'
PLATFORM='/Separate_Scientist_Podium_20261126/Deck/Platform'
LAB='/Separate_Scientist_Podium_20261126/Future_Research_Lab_20261126'
CONSOLE=LAB+'/SideConsoleDisplay'

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(ROOT):raise RuntimeError('The survey drone and manta robot already exist.')
 water=stage.GetPrimAtPath(WATER);platform=stage.GetPrimAtPath(PLATFORM);lab=stage.GetPrimAtPath(LAB)
 if not water or not platform or not lab or not stage.GetPrimAtPath(CONSOLE):raise RuntimeError('Water, scientist platform, or lab console is missing.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the future Y-up centimeter scene.')
 wa=water.GetAttribute('xformOp:translate');keys=wa.GetTimeSamples() if wa else []
 if len(keys)<2:raise RuntimeError('The existing water animation was not found.')
 old=stage.GetPrimAtPath(OLD)
 if old and UsdGeom.Imageable(old).GetVisibilityAttr().GetTimeSamples():raise RuntimeError('Previous drone visibility is animated; inspect it before replacing.')
 def bounds(p,t):return UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
 t0=float(stage.GetStartTimeCode());end=float(stage.GetEndTimeCode()); wb=bounds(water,t0);pb=bounds(platform,t0)
 if wb.IsEmpty() or pb.IsEmpty() or end<=t0:raise RuntimeError('Cannot measure the stage or lab platform.')
 surface=wb.GetMax()[1];base=float(wa.Get(t0)[1]);center=pb.GetMidpoint();top=pb.GetMax()[1]
 # A small staging point outside the lab railing avoids both researchers.
 dock=(pb.GetMax()[0]+70.,center[2]+40.)
 sample=(pb.GetMax()[0]+360.,center[2]-370.)
 manta_pos=(pb.GetMax()[0]+450.,center[2]-660.)
 if any(not (wb.GetMin()[0]<x<wb.GetMax()[0] and wb.GetMin()[2]<z<wb.GetMax()[2]) for x,z in (dock,sample,manta_pos)):raise RuntimeError('Proposed robot path falls outside the water.')
 before=layer.ExportToString()
 try:
  if old:UsdGeom.Imageable(old).MakeInvisible()
  UsdGeom.Xform.Define(stage,ROOT)
  def mat(name,color,emission=0,metal=0,opacity=1):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+name);s=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+name+'/Shader');s.CreateIdAttr('UsdPreviewSurface')
   for n,typ,v in [('diffuseColor',Sdf.ValueTypeNames.Color3f,Gf.Vec3f(*color)),('emissiveColor',Sdf.ValueTypeNames.Color3f,Gf.Vec3f(*(v*emission for v in color))),('roughness',Sdf.ValueTypeNames.Float,.35),('metallic',Sdf.ValueTypeNames.Float,metal),('opacity',Sdf.ValueTypeNames.Float,opacity)]:s.CreateInput(n,typ).Set(v)
   m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m
  white=mat('Ceramic',(.72,.80,.81),metal=.25);dark=mat('Graphite',(.035,.065,.08),metal=.6);cyan=mat('Cyan',(.08,.72,.82),.6,.15);gold=mat('Probe',(.95,.56,.12),.18,.1);wing=mat('MantaShell',(.07,.14,.18),.02,.7);signal=mat('ScanSignal',(.07,.66,.75),.4,0,.75)
  def cube(path,pos,size,material):
   c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
  def sphere(path,pos,size,material):
   s=UsdGeom.Sphere.Define(stage,path);s.CreateRadiusAttr(1);s.AddTranslateOp().Set(Gf.Vec3d(*pos));s.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(s.GetPrim()).Bind(material);return s
  def curves(path,lines,material,width):
   c=UsdGeom.BasisCurves.Define(stage,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(a) for a in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for line in lines for p in line]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
  def ring(path,r,material,width=2):
   return curves(path,[[(r*math.cos(2*math.pi*i/48),0,r*math.sin(2*math.pi*i/48)) for i in range(49)]],material,width)
  pad=UsdGeom.Xform.Define(stage,ROOT+'/Lab_Landing_Pad');pad_move=pad.AddTranslateOp()
  sphere(ROOT+'/Lab_Landing_Pad/Deck',(0,0,0),(69,5,62),dark)
  ring(ROOT+'/Lab_Landing_Pad/Guide',49,cyan,2)
  D=ROOT+'/Survey_Drone';d=UsdGeom.Xform.Define(stage,D);move=d.AddTranslateOp();tilt=d.AddRotateXYZOp()
  sphere(D+'/WaterproofHull',(0,0,0),(52,19,35),white);sphere(D+'/LowerHull',(0,-8,0),(46,15,30),dark)
  cube(D+'/TopPanel',(0,17,0),(45,8,36),dark);cube(D+'/LightStrip',(2,23,0),(33,2,29),cyan)
  sphere(D+'/ForwardSensor',(49,3,0),(8,8,9),cyan)
  for i,(x,z) in enumerate(((-47,-42),(-47,42),(47,-42),(47,42))):
   basepath=D+'/Rotor_%d'%i;support=UsdGeom.Xform.Define(stage,basepath);support.AddTranslateOp().Set(Gf.Vec3d(x,6,z))
   ring(basepath+'/ProtectiveGuard',22,dark,3);sphere(basepath+'/Hub',(0,3,0),(5,5,5),white)
   r=UsdGeom.Xform.Define(stage,basepath+'/Blades');rot=r.AddRotateYOp()
   cube(basepath+'/Blades/A',(0,3,0),(36,1.8,4),dark);cube(basepath+'/Blades/B',(0,3,0),(4,1.8,36),dark)
   rot.Set(0,Usd.TimeCode(t0));rot.Set(360*25,Usd.TimeCode(end))
  probe=UsdGeom.Xform.Define(stage,D+'/Probe');probe_move=probe.AddTranslateOp()
  cube(D+'/Probe/Stem',(0,-17,0),(4,25,4),dark);sphere(D+'/Probe/Sensor',(0,-31,0),(6,6,6),gold)
  M=ROOT+'/Manta_Robot';manta=UsdGeom.Xform.Define(stage,M);mpos=manta.AddTranslateOp();mrot=manta.AddRotateYOp()
  sphere(M+'/Core',(0,1,0),(55,14,29),wing);sphere(M+'/Sensor',(44,5,0),(8,5,9),cyan)
  # Twin swept fins form a compact manta silhouette viewed from above.
  mesh=UsdGeom.Mesh.Define(stage,M+'/SweptWings');mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for v in [(-40,4,0),(16,7,0),(-25,1,105),(-74,0,115),(-40,4,0),(16,7,0),(-25,1,-105),(-74,0,-115)]]));mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4,4]));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([0,1,2,3,7,6,5,4]));mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(wing)
  curves(M+'/WingLights',[[(-69,3,110),(-26,4,101),(8,8,2)],[(-69,3,-110),(-26,4,-101),(8,8,-2)]],cyan,2.8)
  curves(M+'/Tail',[[(-42,4,0),(-95,2,0),(-125,1,0)]],dark,4)
  scan=UsdGeom.Xform.Define(stage,M+'/ScanPulse');scan.AddTranslateOp().Set(Gf.Vec3d(0,8,0));pulse_scale=scan.AddScaleOp();ring(M+'/ScanPulse/Ring',35,signal,1.5)
  # Signal is attached to the existing lab, so its transform follows it.
  beacon=UsdGeom.Sphere.Define(stage,LAB+'/Robot_Sample_Received_20261128');beacon.CreateRadiusAttr(1);beacon.AddTranslateOp().Set(Gf.Vec3d(92,109,-135));beacon.AddScaleOp().Set(Gf.Vec3f(3,5,5));UsdShade.MaterialBindingAPI.Apply(beacon.GetPrim()).Bind(cyan)
  beacon_vis=UsdGeom.Imageable(beacon).GetVisibilityAttr()
  def blend(a,b,t):
   q=max(0.,min(1.,t));q=q*q*(3-2*q);return a+(b-a)*q
  # Phases: takeoff, transit, descent, sample, ascent, return to lab.
  frames=sorted(set([t0,end]+[float(t) for t in keys]+[t0+i*5 for i in range(int((end-t0)//5)+1)]))
  for t in frames:
   p=(t-t0)/(end-t0);rise=float(wa.Get(Usd.TimeCode(t))[1])-base;water_y=surface+rise
   pad_move.Set(Gf.Vec3d(dock[0],top+rise,dock[1]),Usd.TimeCode(t))
   if p<.13:x,z=dock;alt=blend(top+rise+22,water_y+300,p/.13)
   elif p<.32:q=(p-.13)/.19;x=blend(dock[0],sample[0],q);z=blend(dock[1],sample[1],q);alt=water_y+300
   elif p<.45:x,z=sample;alt=blend(water_y+300,water_y+16,(p-.32)/.13)
   elif p<.62:x,z=sample;alt=water_y+16+1.5*math.sin(p*90)
   elif p<.74:x,z=sample;alt=blend(water_y+16,water_y+300,(p-.62)/.12)
   elif p<.9:q=(p-.74)/.16;x=blend(sample[0],dock[0],q);z=blend(sample[1],dock[1],q);alt=water_y+300
   else:x,z=dock;alt=blend(water_y+300,top+rise+22,(p-.9)/.1)
   move.Set(Gf.Vec3d(x,alt,z),Usd.TimeCode(t));tilt.Set(Gf.Vec3f(0,15*math.sin(p*math.pi*2),2*math.sin(p*math.pi*4) if .05<p<.9 else 0),Usd.TimeCode(t))
   dip=0 if p<.46 or p>.62 else min(1.,(p-.46)/.035,(.62-p)/.035)
   probe_move.Set(Gf.Vec3d(0,-17*dip,0),Usd.TimeCode(t))
   mpos.Set(Gf.Vec3d(manta_pos[0]+65*math.sin(2*math.pi*p),water_y+5+1.2*math.sin(8*math.pi*p),manta_pos[1]+100*math.sin(math.pi*p)),Usd.TimeCode(t));mrot.Set(18*math.sin(2*math.pi*p),Usd.TimeCode(t))
   q=((p-.48)*5)%1 if .48<=p<=.70 else 0.;pulse_scale.Set(Gf.Vec3f(.05+q*2.2,1,.05+q*2.2),Usd.TimeCode(t))
   beacon_vis.Set('inherited' if .53<=p<=.70 and int((p-.53)*40)%2==0 else 'invisible',Usd.TimeCode(t))
  if wa.GetTimeSamples()!=keys:raise RuntimeError('Water animation unexpectedly changed.')
  print('Flying research drone, manta robot, and lab signal added; stage not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the stage.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
