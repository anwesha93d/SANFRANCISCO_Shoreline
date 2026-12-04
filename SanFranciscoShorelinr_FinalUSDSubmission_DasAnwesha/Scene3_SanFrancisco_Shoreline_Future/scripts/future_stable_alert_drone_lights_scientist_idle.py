"""Stabilize the alert, restore small drone lights and add scientist idle.

Run once with playback paused after the transparent-drone-screen update.
The alert is illustrative, not live sensor data. The open scene is not saved.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

MARK='/Future_Stable_Alert_Drone_Lights_Scientist_Idle_20261129'
SCREEN='/Future_Transparent_Drone_Screen_Subtle_Lights_20261129'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
PATROL='/Future_Visible_Manta_Research_Robot_20261128/Craft'
CAMERA='/Waterfront_Full_View_Camera_20261123'
WATER='/World/Water'
MALE='/Separate_Scientist_Podium_20261126/Researcher_Male'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def rot(axis,degrees):return Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),float(degrees)).GetQuat())

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The stable alert and scientist idle update is already present.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 screen,drone,patrol,camera,water,male=[need(stage,p) for p in (SCREEN,DRONE,PATROL,CAMERA,WATER,MALE)]
 image=UsdGeom.Imageable(screen);visibility=image.GetVisibilityAttr();wa=water.GetAttribute('xformOp:translate')
 pose=UsdSkel.Animation(need(stage,MALE+'/StandingPose'));ra=pose.GetRotationsAttr();joint_names=pose.GetJointsAttr().Get();joints={str(j).split('/')[-1]:i for i,j in enumerate(joint_names)}
 requested=('L_Thigh','L_Calf','L_Foot','L_ToeBase','R_Thigh','R_Calf','R_Foot','R_ToeBase')
 if any(n not in joints for n in requested):raise RuntimeError('The male scientist leg rig differs from the expected scene.')
 pose_keys=ra.GetTimeSamples();water_keys=wa.GetTimeSamples() if wa else []
 if len(pose_keys)<10 or len(water_keys)<2:raise RuntimeError('Existing scientist or water animation is missing.')
 if not stage.GetPrimAtPath(SCREEN+'/SmallSynchronizedAmberLights/Surface'):raise RuntimeError('Apply the transparent drone screen update first.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 geometries=[]
 for name in ('Panel','ScreenFrame','Lettering','InterfaceDetails'):
  p=need(stage,SCREEN+'/'+name);a=p.GetAttribute('points')
  if not a or len(a.GetTimeSamples())<10:raise RuntimeError('The alert screen geometry differs from the expected scene: '+name)
  geometries.append(a)
 points_keys=geometries[0].GetTimeSamples()
 times=sorted(set([start,end]+points_keys+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*v for v in (.44,.49,.80,.86)]))
 # Keep a snapshot of the unmodified screen at every key before rewriting.
 original_points=[[Vt.Vec3fArray(a.Get(Usd.TimeCode(t))) for t in times] for a in geometries]
 scientist_before=[Vt.QuatfArray(ra.Get(Usd.TimeCode(t))) for t in pose_keys]
 water_before=[wa.Get(t) for t in water_keys]
 drone_ops=[]
 for prim in (drone,patrol):
  for op in UsdGeom.Xformable(prim).GetOrderedXformOps():
   a=op.GetAttr();keys=a.GetTimeSamples();drone_ops.append((a,keys,[a.Get(t) for t in keys]))
 lights=[]
 for base in (DRONE,PATROL):
  for i in range(4):lights.append(need(stage,base+'/Blinking_Sensors_20261129/Lens_%d'%i))
 lights.extend((need(stage,DRONE+'/ForwardSensor'),need(stage,PATROL+'/Sensor_Optic')))
 material_paths=(('TransparentNavyGlass',.26),('ScreenCyan',.85),('ScreenText',1.),('AlertAmber',.85))
 materials=[(UsdShade.Shader(need(stage,SCREEN+'/'+name+'/Surface')),opacity) for name,opacity in material_paths]
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  # Stable material opacity avoids transparent-surface sorting changes. The
  # screen opens and closes in size while retaining its separate text depth.
  for shader,opacity in materials:
   a=shader.GetInput('opacity').GetAttr();a.Clear();a.Set(float(opacity))
  visibility.Clear();visibility.Set('invisible')
  point_attrs=[a for a in geometries]
  for index,t in enumerate(times):
   p=(t-start)/(end-start);open_amount=smooth((p-.44)/.05);close_amount=1-smooth((p-.80)/.06);amount=open_amount*close_amount
   baseline=original_points[0][index];center=(Gf.Vec3d(baseline[0])+Gf.Vec3d(baseline[2]))*.5
   cm=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(camera);front=cm.TransformDir(Gf.Vec3d(0,0,1));front.Normalize()
   for j,a in enumerate(point_attrs):
    transformed=[]
    for value in original_points[j][index]:
     v=Gf.Vec3d(value)-center;depth=v*front;plane=v-front*depth;transformed.append(Gf.Vec3f(*(center+plane*amount+front*depth)))
    a.Set(Vt.Vec3fArray(transformed),Usd.TimeCode(t))
   visibility.Set('inherited' if amount>.001 else 'invisible',Usd.TimeCode(t))
  # Lamps remain visible in their dim phase and pulse together. Rebinding
  # only these small lenses leaves the drone body and rotor trim steady.
  mat=UsdShade.Material.Define(stage,MARK+'/AmberIndicator');shader=UsdShade.Shader.Define(stage,MARK+'/AmberIndicator/Surface');shader.CreateIdAttr('UsdPreviewSurface')
  shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.72,.30,.035));shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.35,.12,.01));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.23);shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(.15);mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
  for i,p in enumerate(lights):
   UsdShade.MaterialBindingAPI.Apply(p).Bind(mat)
   if i<8:UsdGeom.Sphere(p).GetRadiusAttr().Set(5. if i<4 else 6.)
  for t in times:
   wave=.5+.5*math.cos(2*math.pi*(t-start)/75.);strength=.35+.85*wave
   shader.GetInput('emissiveColor').Set(Gf.Vec3f(strength,.34*strength,.035*strength),Usd.TimeCode(t))
  # Change leg and foot joints only; do not modify the scientist's head,
  # torso, arms, hands, source times, translations, or stage placement.
  for t,original in zip(pose_keys,scientist_before):
   q=Vt.QuatfArray(original);wave=math.sin(2*math.pi*(t-start)/240.)
   for side,sign in (('L',1.),('R',-1.)):
    for name,angle in ((side+'_Thigh',.55*sign*wave),(side+'_Calf',-.85*sign*wave),(side+'_Foot',.55*sign*wave),(side+'_ToeBase',.45*sign*wave)):
     i=joints[name];q[i]=original[i]*rot((1,0,0),angle)
   ra.Set(q,Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_before:raise RuntimeError('The sea-level animation changed unexpectedly.')
  for a,keys,values in drone_ops:
   if a.GetTimeSamples()!=keys or [a.Get(t) for t in keys]!=values:raise RuntimeError('A drone flight path changed unexpectedly.')
  if ra.GetTimeSamples()!=pose_keys:raise RuntimeError('The scientist gesture timing changed unexpectedly.')
  unchanged=[i for i in range(len(joint_names)) if i not in {joints[n] for n in requested}]
  for t,original in zip(pose_keys,scientist_before):
   now=ra.Get(Usd.TimeCode(t))
   if any(now[i]!=original[i] for i in unchanged):raise RuntimeError('A non-leg scientist joint changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Stable illustrative alert, synchronized amber indicators and subtle planted scientist idle.')
  print('Alert, drone indicators and scientist idle updated. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
