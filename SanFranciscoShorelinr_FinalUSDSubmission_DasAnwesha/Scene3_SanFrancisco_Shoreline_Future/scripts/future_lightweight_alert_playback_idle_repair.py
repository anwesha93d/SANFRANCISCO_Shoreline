"""Repair the alert and visibility, using a lighter animated screen.

Run once in the open Future scene with playback paused. Supports a scene with
or without the immediately preceding stable-alert update. The alert is an
illustrative graphic. The script does not save or retime the USD stage.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

MARK='/Future_Lightweight_Alert_Playback_Idle_Repair_20261129'
PRIOR='/Future_Stable_Alert_Drone_Lights_Scientist_Idle_20261129'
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
def rot(degrees):return Gf.Quatf(Gf.Rotation(Gf.Vec3d(1,0,0),float(degrees)).GetQuat())
def hide(p):
 a=UsdGeom.Imageable(p).GetVisibilityAttr();a.Set('invisible')
 for t in a.GetTimeSamples():a.Set('invisible',Usd.TimeCode(t))

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The lightweight alert repair is already present.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 screen,drone,patrol,camera,water,male=[need(stage,p) for p in (SCREEN,DRONE,PATROL,CAMERA,WATER,MALE)]
 geom=[need(stage,SCREEN+'/'+name) for name in ('Panel','ScreenFrame','Lettering','InterfaceDetails')]
 if any(not p.GetAttribute('points') for p in geom):raise RuntimeError('The transparent alert screen geometry is missing.')
 wa=water.GetAttribute('xformOp:translate');water_keys=wa.GetTimeSamples() if wa else []
 pose=UsdSkel.Animation(need(stage,MALE+'/StandingPose'));ra=pose.GetRotationsAttr();pose_keys=ra.GetTimeSamples();joint_names=pose.GetJointsAttr().Get();joints={str(j).split('/')[-1]:i for i,j in enumerate(joint_names)}
 leg_names=('L_Thigh','L_Calf','L_Foot','L_ToeBase','R_Thigh','R_Calf','R_Foot','R_ToeBase')
 if len(water_keys)<2 or len(pose_keys)<10 or any(n not in joints for n in leg_names):raise RuntimeError('Existing water or scientist animation differs from the expected scene.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 had_prior=bool(stage.GetPrimAtPath(PRIOR));reference=start+(end-start)*.55;ref=Usd.TimeCode(reference)
 ref_cache=UsdGeom.XformCache(ref);cm=ref_cache.GetLocalToWorldTransform(camera);right=cm.TransformDir(Gf.Vec3d(1,0,0));up=cm.TransformDir(Gf.Vec3d(0,1,0));front=cm.TransformDir(Gf.Vec3d(0,0,1));right.Normalize();up.Normalize();front.Normalize()
 arrays=[p.GetAttribute('points').Get(ref) for p in geom]
 if any(not v for v in arrays) or len(arrays[0])!=4:raise RuntimeError('The screen geometry differs from the expected four-corner display.')
 center=(Gf.Vec3d(arrays[0][0])+Gf.Vec3d(arrays[0][2]))*.5
 local=[]
 for arr in arrays:
  values=[]
  for point in arr:
   d=Gf.Vec3d(point)-center;values.append(Gf.Vec3f(d*right,d*up,d*front))
  local.append(Vt.Vec3fArray(values))
 keys=sorted(set([start,end]+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*p for p in (.44,.49,.80,.86)]+drone.GetAttribute('xformOp:translate').GetTimeSamples()))
 water_before=[wa.Get(t) for t in water_keys];pose_before=[Vt.QuatfArray(ra.Get(t)) for t in pose_keys];drone_attrs=[]
 for prim in (drone,patrol):
  for op in UsdGeom.Xformable(prim).GetOrderedXformOps():
   a=op.GetAttr();k=a.GetTimeSamples();drone_attrs.append((a,k,[a.Get(t) for t in k]))
 lights=[]
 for path in (DRONE,PATROL):
  for i in range(4):lights.append(need(stage,path+'/Blinking_Sensors_20261129/Lens_%d'%i))
 lights.extend((need(stage,DRONE+'/ForwardSensor'),need(stage,PATROL+'/Sensor_Optic')))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  for p in geom:hide(p)
  def material(name,color,opacity,emission,rough=.35):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);sh=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  mats=[material('TransparentGlass',(.012,.055,.075),.26,(.002,.009,.012))[0],material('ScreenFrame',(.08,.65,.72),.85,(.035,.23,.26))[0],material('ScreenText',(.78,.88,.86),1.,(.30,.37,.34))[0],material('ScreenAccent',(.9,.44,.08),.85,(.24,.08,.008))[0]]
  rig=UsdGeom.Xform.Define(stage,MARK+'/ScreenRig');matrix_op=rig.AddTransformOp();vis=UsdGeom.Imageable(rig).GetVisibilityAttr();vis.Set('invisible')
  panel=UsdGeom.Mesh.Define(stage,MARK+'/ScreenRig/Panel');panel.CreatePointsAttr(local[0]);panel.CreateFaceVertexCountsAttr(UsdGeom.Mesh(geom[0]).GetFaceVertexCountsAttr().Get());panel.CreateFaceVertexIndicesAttr(UsdGeom.Mesh(geom[0]).GetFaceVertexIndicesAttr().Get());panel.CreateSubdivisionSchemeAttr('none');panel.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(panel.GetPrim()).Bind(mats[0])
  for index,name in enumerate(('ScreenFrame','Lettering','InterfaceDetails'),1):
   src=UsdGeom.BasisCurves(geom[index]);c=UsdGeom.BasisCurves.Define(stage,MARK+'/ScreenRig/'+name);c.CreateTypeAttr(src.GetTypeAttr().Get());c.CreateWrapAttr(src.GetWrapAttr().Get());c.CreateCurveVertexCountsAttr(src.GetCurveVertexCountsAttr().Get());c.CreateWidthsAttr(src.GetWidthsAttr().Get());c.SetWidthsInterpolation(src.GetWidthsInterpolation());c.CreatePointsAttr(local[index]);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mats[index])
  for t in keys:
   p=(t-start)/(end-start);amount=smooth((p-.44)/.05)*(1-smooth((p-.80)/.06));s=max(.0001,amount);c=UsdGeom.XformCache(Usd.TimeCode(t));dm=c.GetLocalToWorldTransform(drone);cm=c.GetLocalToWorldTransform(camera);r=cm.TransformDir(Gf.Vec3d(1,0,0));u=cm.TransformDir(Gf.Vec3d(0,1,0));f=cm.TransformDir(Gf.Vec3d(0,0,1));r.Normalize();u.Normalize();f.Normalize();origin=dm.ExtractTranslation()+Gf.Vec3d(0,150,0)-r*75
   transform=Gf.Matrix4d(r[0]*s,r[1]*s,r[2]*s,0,u[0]*s,u[1]*s,u[2]*s,0,f[0],f[1],f[2],0,origin[0],origin[1],origin[2],1)
   matrix_op.Set(transform,Usd.TimeCode(t));vis.Set('inherited' if amount>.001 else 'invisible',Usd.TimeCode(t))
  lamp,shader=material('ClearlyVisibleAmber',(.9,.38,.045),1.,(.4,.14,.01),.22)
  for i,p in enumerate(lights):
   UsdShade.MaterialBindingAPI.Apply(p).Bind(lamp)
   if i<8:UsdGeom.Sphere(p).GetRadiusAttr().Set(6. if i<4 else 7.)
  for t in keys:
   pulse=.5+.5*math.cos(2*math.pi*(t-start)/60.);brightness=.28+1.15*pulse
   shader.GetInput('emissiveColor').Set(Gf.Vec3f(brightness,.34*brightness,.035*brightness),Usd.TimeCode(t))
  # The prior leg motion, if present, is removed before adding a slightly
  # more visible standing weight shift. All other joint values are copied.
  for t,original in zip(pose_keys,pose_before):
   wave=math.sin(2*math.pi*(t-start)/240.);q=Vt.QuatfArray(original)
   for side,sign in (('L',1.),('R',-1.)):
    for suffix,old_factor,new_factor in (('Thigh',.55,1.0),('Calf',-.85,-1.45),('Foot',.55,1.1),('ToeBase',.45,.9)):
     i=joints[side+'_'+suffix];old=old_factor*sign*wave if had_prior else 0.;new=new_factor*sign*wave;q[i]=original[i]*rot(-old)*rot(new)
   ra.Set(q,Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_before:raise RuntimeError('The sea-level animation changed unexpectedly.')
  for a,k,v in drone_attrs:
   if a.GetTimeSamples()!=k or [a.Get(t) for t in k]!=v:raise RuntimeError('A drone flight path changed unexpectedly.')
  untouched=[i for i in range(len(joint_names)) if i not in {joints[n] for n in leg_names}]
  if ra.GetTimeSamples()!=pose_keys or any(any(ra.Get(t)[i]!=old[i] for i in untouched) for t,old in zip(pose_keys,pose_before)):raise RuntimeError('The scientist hand or other non-leg animation changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Lightweight illustrative transparent alert, synchronized amber lamps, and planted scientist idle.')
  print('Lightweight alert, visible amber indicators and scientist idle are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 timeline=omni.timeline.get_timeline_interface()
 if timeline.is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
 # Real-time playback may skip frames if rendering is slower than the stage
 # rate; this changes a preview setting, not the stage timecodes or data.
 try:
  if hasattr(timeline,'set_play_every_frame'):
   timeline.set_play_every_frame(False);print('Real-time preview requested: frames may be skipped when the viewport is busy.')
  elif hasattr(timeline,'set_fast_mode'):
   timeline.set_fast_mode(False);print('Real-time preview requested: frames may be skipped when the viewport is busy.')
  else:print('Playback mode was not changed; check Composer timeline settings.')
 except Exception as e:print('Playback mode was not changed:',str(e))
