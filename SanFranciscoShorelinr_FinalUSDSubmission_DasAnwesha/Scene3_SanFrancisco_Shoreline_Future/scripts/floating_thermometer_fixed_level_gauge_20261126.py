"""Add an anchored water-level staff beside the floating thermometer.

The float and scale depict the authored scene's water surface relative to the
2030 baseline. They are timeline-driven illustrations, not live sensor data
or a fluid simulation; shader-only surface waves are not sampled. Open stage
only. No scene is saved.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

WATER=Sdf.Path('/World/Water')
METER=Sdf.Path('/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer')
ROOT=Sdf.Path('/Fixed_Water_Level_Staff_20261126')
CAM=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
TICKS=(0,50,100,150)
DIGITS={'0':('a','b','c','d','e','f'),'1':('b','c'),'5':('a','f','g','c','d')}

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element missing: '+str(path))
 return p
def bounds(s,path,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(req(s,path)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b
def material(s,path,color,emission=(0,0,0),rough=.5):
 m=UsdShade.Material.Define(s,path);sh=UsdShade.Shader.Define(s,path.AppendChild('Surface'));sh.CreateIdAttr('UsdPreviewSurface')
 for n,v in (('diffuseColor',color),('emissiveColor',emission)):sh.CreateInput(n,Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*v))
 sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
def cube(s,path,pos,size,mat):
 c=UsdGeom.Cube.Define(s,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
def line(s,path,lines,mat,width=1.2):
 c=UsdGeom.BasisCurves.Define(s,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(x) for x in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for segment in lines for p in segment]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
def number(s,path,value,x,y,mat):
 segments={'a':((0,10),(6,10)),'b':((6,10),(6,5)),'c':((6,5),(6,0)),'d':((0,0),(6,0)),'e':((0,5),(0,0)),'f':((0,10),(0,5)),'g':((0,5),(6,5))};lines=[]
 for i,ch in enumerate(str(value)):
  for name in DIGITS[ch]:lines.append([(x+8*i+a,y+b,4.0) for a,b in segments[name]])
 line(s,path,lines,mat,1.1)
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(ROOT):raise RuntimeError('The water-level staff is already present.')
 for p in (WATER,METER,CAM):req(s,p)
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1.e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 water=req(s,WATER).GetAttribute('xformOp:translate')
 if not water or not water.GetTimeSamples():raise RuntimeError('The water-rise animation is missing.')
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode());times=sorted(set([start,end]+[float(t) for t in water.GetTimeSamples() if start<=t<=end]))
 if len(times)<2 or end<=start:raise RuntimeError('Unexpected water timeline.')
 surface0=float(bounds(s,WATER,start).GetMax()[1]);values=[(t,float(bounds(s,WATER,t).GetMax()[1])-surface0) for t in times]
 if any(not math.isfinite(y) or y<-.2 or y>149.5 for _,y in values):raise RuntimeError('Water rise falls outside the staff\'s 0–150 cm scale.')
 if any(values[i+1][1]+.01<values[i][1] for i in range(len(values)-1)):raise RuntimeError('Unexpected water-rise animation.')
 # Use the existing thermometer's measured front and right directions, but
 # anchor the staff in world space: the float, not the whole ruler, moves.
 xf=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(req(s,METER));right=xf.TransformDir(Gf.Vec3d(1,0,0));front=xf.TransformDir(Gf.Vec3d(0,0,1));right[1]=front[1]=0
 if right.GetLength()<1.e-6 or front.GetLength()<1.e-6:raise RuntimeError('Cannot determine thermometer orientation.')
 right.Normalize();front.Normalize()
 if abs(right*front)>.01:raise RuntimeError('Thermometer transform is unexpectedly skewed.')
 location=xf.Transform(Gf.Vec3d(-145,0,0));location[1]=surface0
 matrix=Gf.Matrix4d(right[0],0,right[2],0,0,1,0,0,front[0],0,front[2],0,location[0],location[1],location[2],1)
 original=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(s,ROOT);root.AddTransformOp().Set(matrix);root.GetPrim().SetCustomDataByKey('description','Fixed staff and animated float show the authored water rise relative to 2030; not a live measurement.')
  looks=ROOT.AppendChild('Looks');UsdGeom.Scope.Define(s,looks)
  metal,_=material(s,looks.AppendChild('Housing'),(.055,.10,.13),rough=.42)
  face,_=material(s,looks.AppendChild('Face'),(.012,.035,.05),rough=.5)
  tick,_=material(s,looks.AppendChild('Tick'),(.72,.80,.81),(.06,.08,.08))
  cyan,_=material(s,looks.AppendChild('Guides'),(.04,.49,.56),(.02,.21,.25))
  rise,shader=material(s,looks.AppendChild('FloatSignal'),(.98,.76,.07),(.22,.10,.008))
  cube(s,ROOT.AppendChild('AnchorPost'),(0,47,-3),(9,264,9),metal)
  cube(s,ROOT.AppendChild('ScaleHousing'),(0,85,-2),(52,182,6),metal)
  cube(s,ROOT.AppendChild('ScaleFace'),(0,85,1.5),(48,178,1),face)
  cube(s,ROOT.AppendChild('LeftEdge'),(-24,85,2.4),(1.4,177,1.2),cyan)
  cube(s,ROOT.AppendChild('RightEdge'),(24,85,2.4),(1.4,177,1.2),cyan)
  cube(s,ROOT.AppendChild('ScaleTrack'),(-10,75,3),(1.4,150,1),tick)
  for v in TICKS:
   cube(s,ROOT.AppendChild('Tick_%d'%v),(-6,v,3.4),(9,1.6,1),tick)
   number(s,ROOT.AppendChild('Label_%d'%v),v,0,v-5,tick)
  line(s,ROOT.AppendChild('CentimeterLabel'),[[(-7,171,4),(-12,171,4),(-12,163,4),(-7,163,4)], [(-3,163,4),(-3,171,4),(1,167,4),(5,171,4),(5,163,4)]],tick,1.1)
  # A float partially intersects the nominal water; its index follows the
  # same world-height samples as the modeled surface.
  f=UsdGeom.Xform.Define(s,ROOT.AppendChild('MovingFloat'));move=f.AddTranslateOp();move.Set(Gf.Vec3d(0,0,0))
  sphere=UsdGeom.Sphere.Define(s,f.GetPath().AppendChild('Float'));sphere.CreateRadiusAttr(12);sphere.AddTranslateOp().Set(Gf.Vec3d(-36,2,2));sphere.AddScaleOp().Set(Gf.Vec3f(1,.65,1));UsdShade.MaterialBindingAPI.Apply(sphere.GetPrim()).Bind(rise)
  cube(s,f.GetPath().AppendChild('IndicatorArm'),(-23,0,3),(26,3,4),rise)
  cube(s,f.GetPath().AppendChild('Index'),(-10,0,4.5),(8,4,2),rise)
  color=shader.GetInput('diffuseColor');emission=shader.GetInput('emissiveColor')
  for t,y in values:
   frac=max(0.,min(1.,y/150.));move.Set(Gf.Vec3d(0,y,0),Usd.TimeCode(t))
   color.Set(Gf.Vec3f(1.,.78-.38*frac,.04),Usd.TimeCode(t));emission.Set(Gf.Vec3f(.2,.10-.055*frac,.004),Usd.TimeCode(t))
  # Verify the water and staff remain synchronized between keyframes as well.
  checks=sorted(set(times+[(times[i]+times[i+1])/2 for i in range(len(times)-1)]))
  for t in checks:
   expected=float(bounds(s,WATER,t).GetMax()[1]);height=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(f.GetPrim()).ExtractTranslation()[1]
   if abs(expected-height)>.02:raise RuntimeError('The staff float does not match the water at frame '+str(t))
  print('Fixed water-level staff added. Float follows the scene water; scene is not saved.')
 except Exception:
  if not layer.ImportFromString(original) or layer.ExportToString()!=original:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
