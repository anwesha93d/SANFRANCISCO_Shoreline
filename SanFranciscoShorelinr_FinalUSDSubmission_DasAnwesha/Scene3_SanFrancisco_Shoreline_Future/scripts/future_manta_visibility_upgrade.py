"""Make the future waterfront's surface research robot visible in the wide shot.

Replaces only the previous manta, if present, with a light armored research
craft with amber identification, a short sensor mast and a restrained scan.
Animation is illustrative, not a real sensor, buoyancy, wave or fluid solver.
Water, flying drone, sea-level data, render settings and existing lab remain
untouched. Run with playback paused; this script does not save the stage.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

ROOT='/Future_Visible_Manta_Research_Robot_20261128'
OLD='/Future_Aerial_And_Manta_20261128/Manta_Robot'
WATER='/World/Water'
PLATFORM='/Separate_Scientist_Podium_20261126/Deck/Platform'
CAMERA='/Waterfront_Full_View_Camera_20261123'

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(ROOT):raise RuntimeError('The visible surface robot is already present.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 water=stage.GetPrimAtPath(WATER);platform=stage.GetPrimAtPath(PLATFORM);camera=stage.GetPrimAtPath(CAMERA)
 if not water or not platform or not camera:raise RuntimeError('Water, research platform, or camera is missing.')
 wa=water.GetAttribute('xformOp:translate');times=list(wa.GetTimeSamples()) if wa else []
 if len(times)<2:raise RuntimeError('The authored water-rise animation was not found.')
 t0=float(stage.GetStartTimeCode());end=float(stage.GetEndTimeCode())
 if end<=t0:raise RuntimeError('The stage timeline is empty.')
 def bbox(p,t):return UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
 wb=bbox(water,t0);pb=bbox(platform,t0)
 if wb.IsEmpty() or pb.IsEmpty():raise RuntimeError('Cannot measure water or the research platform.')
 surface=float(wb.GetMax()[1]);water_start=wa.Get(Usd.TimeCode(t0));old=stage.GetPrimAtPath(OLD)
 oldvis=UsdGeom.Imageable(old).GetVisibilityAttr() if old else None
 if oldvis and oldvis.GetTimeSamples():raise RuntimeError('The previous manta has animated visibility; inspect before replacement.')
 # Sized for readability, but clear of the humanoid work platform and the
 # waterfront. Relative placement avoids changing the source scene.
 pc=pb.GetMidpoint();anchor_x=float(pb.GetMax()[0])+1160.;anchor_z=float(pc[2])-740.
 if not (wb.GetMin()[0]+350<anchor_x<wb.GetMax()[0]-350 and wb.GetMin()[2]+350<anchor_z<wb.GetMax()[2]-350):raise RuntimeError('The robot path would leave the water.')
 prior_values=[wa.Get(Usd.TimeCode(t)) for t in times];before=layer.ExportToString()
 try:
  if oldvis:oldvis.Set(UsdGeom.Tokens.invisible)
  root=UsdGeom.Xform.Define(stage,ROOT);root.GetPrim().SetCustomDataByKey('description','Illustrative surface research robot. Height follows the existing authored mean sea surface; scanning is animated storytelling, not measured sensor data.')
  def mat(n,color,metal=0,emission=0,opacity=1):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+n);sh=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+n+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.36);sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(float(v)*emission for v in color)));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity)
   m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  ivory,_=mat('Ivory_Ceramic',(.78,.81,.75),.25)
  charcoal,_=mat('Graphite_Panels',(.045,.065,.075),.5)
  orange,_=mat('Amber_Safety_Marks',(.92,.34,.035),.25,.08)
  cyan,_=mat('Sensor_Light',(.04,.55,.65),.15,.28)
  signal,signal_shader=mat('Scan_Pulse',(.08,.55,.65),0,.13,.4)
  def bind(p,m):UsdShade.MaterialBindingAPI.Apply(p).Bind(m)
  def sphere(path,pos,scale,material):
   s=UsdGeom.Sphere.Define(stage,path);s.CreateRadiusAttr(1);s.AddTranslateOp().Set(Gf.Vec3d(*pos));s.AddScaleOp().Set(Gf.Vec3f(*scale));bind(s.GetPrim(),material);return s
  def cube(path,pos,scale,material):
   c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*scale));bind(c.GetPrim(),material);return c
  def mesh(path,vertices,faces,material):
   m=UsdGeom.Mesh.Define(stage,path);m.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for v in vertices]));m.CreateFaceVertexCountsAttr(Vt.IntArray([len(face) for face in faces]));m.CreateFaceVertexIndicesAttr(Vt.IntArray([j for f in faces for j in f]));m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True);bind(m.GetPrim(),material);return m
  def line(path,lines,material,width):
   c=UsdGeom.BasisCurves.Define(stage,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(p) for p in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for l in lines for p in l]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);bind(c.GetPrim(),material);return c
  C=ROOT+'/Craft';craft=UsdGeom.Xform.Define(stage,C);move=craft.AddTranslateOp();yaw=craft.AddRotateYOp();roll=craft.AddRotateXOp()
  sphere(C+'/Buoyant_Hull',(0,0,0),(96,23,43),charcoal)
  sphere(C+'/Upper_Housing',(0,15,0),(82,20,40),ivory)
  sphere(C+'/Front_Sensor',(82,16,0),(17,11,18),charcoal)
  sphere(C+'/Sensor_Optic',(96,18,0),(5,6,8),cyan)
  # Thin, angular swept wings with thickness; light armor remains above water.
  for side in (-1,1):
   sid='Left' if side<0 else 'Right';wing=[(65,22,side*24),(-5,23,side*155),(-86,15,side*168),(-50,13,side*38)]
   vertices=wing+[(x,y-5,z) for x,y,z in wing]
   mesh(C+'/'+sid+'_Swept_Shell',vertices,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],ivory)
   line(C+'/'+sid+'_Wing_Seam',[[(-46,25,side*45),(-62,20,side*145)]],charcoal,2)
   line(C+'/'+sid+'_Wing_Tip',[[(-8,24,side*151),(-80,17,side*166)]],orange,5)
   line(C+'/'+sid+'_Wing_Sensor',[[(-25,26,side*49),(-4,27,side*105)]],cyan,2)
  sphere(C+'/Rear_Drive',(-94,7,0),(17,10,19),charcoal)
  cube(C+'/Instrument_Mast',(3,38,0),(9,48,9),charcoal)
  sphere(C+'/Mast_Collar',(3,62,0),(16,6,16),ivory)
  sphere(C+'/Amber_Beacon',(3,70,0),(8,9,8),orange)
  # Two small concentric waves form a restrained indicator, not a large
  # bright translucent plane. They only appear while the sensor scans.
  pulse=UsdGeom.Xform.Define(stage,C+'/ScanPulse');pulse.AddTranslateOp().Set(Gf.Vec3d(0,-6,0));scale=pulse.AddScaleOp()
  circles=[]
  for radius in (55,75):circles.append([(radius*math.cos(2*math.pi*i/64),0,radius*math.sin(2*math.pi*i/64)) for i in range(65)])
  line(C+'/ScanPulse/Rings',circles,signal,1.8)
  pulsevis=UsdGeom.Imageable(pulse).GetVisibilityAttr();pulsevis.Set(UsdGeom.Tokens.invisible)
  frames=sorted(set([t0,end]+[float(x) for x in times]+[t0+i*5 for i in range(int((end-t0)//5)+1)]))
  for t in frames:
   p=(t-t0)/(end-t0);rise=float(wa.Get(Usd.TimeCode(t))[1]-water_start[1]);phase=2*math.pi*p
   # Smoothly patrol a short visible area; no return jump at the timeline end.
   x=anchor_x+95*math.sin(phase);z=anchor_z+115*math.sin(phase-math.pi/4)
   y=surface+rise+12+1.4*math.sin(phase*3)
   move.Set(Gf.Vec3d(x,y,z),Usd.TimeCode(t));yaw.Set(float(17*math.sin(phase)+12),Usd.TimeCode(t));roll.Set(float(1.3*math.sin(phase*3)),Usd.TimeCode(t))
   scanning=.45<=p<=.70
   pulsevis.Set(UsdGeom.Tokens.inherited if scanning else UsdGeom.Tokens.invisible,Usd.TimeCode(t))
   q=((p-.45)*7)%1 if scanning else 0.;rad=.42+q*.9
   scale.Set(Gf.Vec3f(rad,1,rad),Usd.TimeCode(t))
   signal_shader.GetInput('opacity').Set(float(.48*(1-q) if scanning else 0),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=times or [wa.Get(Usd.TimeCode(t)) for t in times]!=prior_values:raise RuntimeError('The existing water animation unexpectedly changed.')
  print('Visible surface research robot added; prior manta hidden; flying drone and scene data unchanged. Stage not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the scene.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
 apply(omni.usd.get_context().get_stage())
