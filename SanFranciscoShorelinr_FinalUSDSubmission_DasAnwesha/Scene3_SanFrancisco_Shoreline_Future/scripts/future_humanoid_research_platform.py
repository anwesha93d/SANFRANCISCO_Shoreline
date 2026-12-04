"""Add the approved v2 research humanoid on a floating work station.

The named model parts are animated around shoulder, elbow, and neck pivots.
The float, gestures and probe are authored illustrations, not buoyancy or
measured sensor data. Existing water and scene content are not changed or
saved. Run on the open future scene with playback paused.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

ROOT='/Future_Humanoid_Research_Station_20261128'
WATER='/World/Water'
LAB='/Separate_Scientist_Podium_20261126/Deck/Platform'
CAM='/Waterfront_Full_View_Camera_20261123'
ASSET=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts\robot_concept_v2_20261128\Waterfront_Research_Robot_V2.usdc')

def required(s,p):
 prim=s.GetPrimAtPath(p)
 if not prim:raise RuntimeError('Required scene prim missing: '+p)
 return prim

def bounds(s,p,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(required(s,p)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure scene prim: '+p)
 return b

def pivot_rotation(p,axis,degrees):
 return Gf.Matrix4d(1).SetTranslate(-p)*Gf.Matrix4d(1).SetRotate(Gf.Rotation(axis,float(degrees)))*Gf.Matrix4d(1).SetTranslate(p)

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(ROOT):raise RuntimeError('The humanoid research station already exists.')
 if not ASSET.is_file():raise RuntimeError('The approved v2 robot model is missing: '+str(ASSET))
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 water=required(stage,WATER);required(stage,LAB);required(stage,CAM)
 wa=water.GetAttribute('xformOp:translate');keys=wa.GetTimeSamples() if wa else []
 if len(keys)<2:raise RuntimeError('Existing water timeline is missing.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start:raise RuntimeError('Unexpected timeline range.')
 wb=bounds(stage,WATER,start);lab=bounds(stage,LAB,start)
 water0=float(wb.GetMax()[1]);base=wa.Get(start);saved=[wa.Get(t) for t in keys]
 # Toward the open-water left of the lab in the full-view camera.
 x,z=lab.GetMax()[0]+478.,lab.GetMax()[2]+358.
 if not (wb.GetMin()[0]+300<x<wb.GetMax()[0]-300 and wb.GetMin()[2]+300<z<wb.GetMax()[2]-300):raise RuntimeError('Robot station position lies outside the water.')
 before=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(stage,ROOT);travel=root.AddTranslateOp()
  def material(name,color,emission=0,metal=.0):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+name);sh=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+name+'/Shader');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(c*emission for c in color)));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.4);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
  shell=material('Deck',(.48,.58,.59),0,.35);dark=material('DarkMetal',(.035,.075,.085),0,.5);cyan=material('Telemetry',(.08,.66,.72),.55,.05);orange=material('Probe',(.9,.42,.06),.1,.25)
  def cube(path,pos,size,mat):
   c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
  def sphere(path,pos,size,mat):
   c=UsdGeom.Sphere.Define(stage,path);c.CreateRadiusAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
  # 300 cm research float, top 43 cm above nominal ocean surface. The robot
  # and all work equipment share the same root so feet remain on the deck.
  cube(ROOT+'/Deck',(0,35,0),(300,16,285),shell)
  for i,zz in enumerate((-103,103)):cube(ROOT+'/Pontoon_%d'%i,(0,8,zz),(280,45,55),dark)
  for i,zz in enumerate((-136,136)):cube(ROOT+'/DeckEdge_%d'%i,(0,44,zz),(300,3,5),cyan)
  # The camera-side console starts at x=-4, within reach of the right hand
  # at the authored gesture. Its top remains just below the wrist.
  cube(ROOT+'/ConsoleBase',(32,95,0),(52,104,90),dark)
  cube(ROOT+'/ConsoleTop',(32,150,0),(72,7,115),shell)
  cube(ROOT+'/ConsoleScreen',(32,154,0),(52,2,72),dark)
  for i in range(4):cube(ROOT+'/ConsoleIndicator_%d'%i,(20+i*7,155,0),(3,1.5,55),cyan)
  # Probe sits on the forward edge, and descends below nominal sea surface.
  cube(ROOT+'/ProbeArm',(100,65,-92),(112,7,7),dark)
  probe=UsdGeom.Xform.Define(stage,ROOT+'/SamplingProbe');pm=probe.AddTranslateOp()
  cube(ROOT+'/SamplingProbe/Stem',(155,47,-92),(4,36,4),dark)
  sphere(ROOT+'/SamplingProbe/Tip',(155,29,-92),(7,7,7),orange)
  # Feet of the v2 asset sit at local z≈.04 m; compensate for 100x scale.
  rig=UsdGeom.Xform.Define(stage,ROOT+'/Robot');rig.AddTranslateOp().Set(Gf.Vec3d(-35,39,0));rig.AddRotateYOp().Set(90.);rig.AddRotateXOp().Set(-90.);rig.AddScaleOp().Set(Gf.Vec3f(100,100,100))
  model=UsdGeom.Xform.Define(stage,ROOT+'/Robot/Asset');model.GetPrim().GetReferences().AddReference(str(ASSET).replace('\\','/'))
  light=stage.GetPrimAtPath(ROOT+'/Robot/Asset/env_light')
  if light:light.SetActive(False)
  skeleton=required(stage,ROOT+'/Robot/Asset/Waterfront_Research_Robot_V2')
  arm_keywords=('shoulder_casing','upper_arm_structure','elbow_bearing','elbow_cap','forearm_chassis','forearm_ceramic_shell','arm_indicator','wrist_actuator','palm','finger_','thumb')
  lower_keywords=('forearm_chassis','forearm_ceramic_shell','arm_indicator','wrist_actuator','palm','finger_','thumb')
  head_names={'Head_helmet_shell','Helmet_crown_trim','Full_black_sensor_visor','Forward_sensor_band','Left_temple_pivot','Left_temple_cap','Right_temple_pivot','Right_temple_cap'}
  components=[]
  for prim in skeleton.GetChildren():
   n=prim.GetName();side='Right' if n.startswith('Right_') else ('Left' if n.startswith('Left_') else None)
   mode='head' if n in head_names else ('arm' if side and any(a in n for a in arm_keywords) else None)
   if not mode:continue
   xf=UsdGeom.Xformable(prim);original=xf.GetLocalTransformation()
   xf.ClearXformOpOrder();op=xf.AddTransformOp(opSuffix='researchGesture',precision=UsdGeom.XformOp.PrecisionDouble)
   components.append((n,side,mode,any(a in n for a in lower_keywords),original,op))
  if len(components)<30:raise RuntimeError('Robot parts do not match the approved v2 model.')
  frames=sorted(set([start,end]+[float(t) for t in keys]+[start+i*20 for i in range(int((end-start)//20)+1)]))
  for t in frames:
   u=(t-start)/(end-start);rise=float(wa.Get(Usd.TimeCode(t))[1]-base[1]);bob=1.2*math.sin(u*math.pi*4)
   travel.Set(Gf.Vec3d(x,water0+rise+bob,z),Usd.TimeCode(t))
   # Smooth single action sequence: lift right arm, point/work, relax.
   reach=max(0.,min(1.,(u-.12)/.10,(.76-u)/.12));reach=reach*reach*(3-2*reach)
   pm.Set(Gf.Vec3d(0,-50*max(0.,min(1.,(u-.33)/.08,(.67-u)/.08)),0),Usd.TimeCode(t))
   for n,side,mode,lower,original,op in components:
    if mode=='head':
     action=pivot_rotation(Gf.Vec3d(0,0,1.59),Gf.Vec3d(0,0,1),-10*reach+4*math.sin(u*math.pi*4))
     action=action*pivot_rotation(Gf.Vec3d(0,0,1.59),Gf.Vec3d(1,0,0),-6*reach)
    else:
     sign=1 if side=='Right' else -1
     shoulder=Gf.Vec3d(sign*.203,0,1.438);elbow=Gf.Vec3d(sign*.267,-.008,1.205)
     # Right forearm reaches to the work surface; left gives a quieter
     # conversational gesture. Pivot-based animation preserves joint alignment.
     lift=(-55 if side=='Right' else -18)*reach+2*math.sin(u*math.pi*4)
     bend=(18 if side=='Right' else 10)*reach
     action=Gf.Matrix4d(1)
     if lower:action=action*pivot_rotation(elbow,Gf.Vec3d(1,0,0),bend)
     action=action*pivot_rotation(shoulder,Gf.Vec3d(1,0,0),lift)
    op.Set(original*action,Usd.TimeCode(t))
  if wa.GetTimeSamples()!=keys or any(wa.Get(t)!=v for t,v in zip(keys,saved)):raise RuntimeError('Existing ocean keys unexpectedly changed.')
  stage.GetPrimAtPath(ROOT).SetCustomDataByKey('description','Animated research robot on a floating display platform. Motion is illustrative and does not represent sensor readings or a physics simulation.')
  print('Approved v2 humanoid, floating work station and articulated research gestures added. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the scene.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
 apply(omni.usd.get_context().get_stage())
