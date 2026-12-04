from pxr import Usd,UsdGeom,UsdSkel,UsdShade,Gf
import future_stable_alert_drone_lights_scientist_idle as stable
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/Separate_Scientist_Podium_20261126')
wa=s.GetPrimAtPath(stable.WATER).GetAttribute('xformOp:translate');water_keys=wa.GetTimeSamples();water_before=[wa.Get(t) for t in water_keys]
person=s.GetPrimAtPath(stable.MALE);anim=UsdSkel.Animation(s.GetPrimAtPath(stable.MALE+'/StandingPose'));ra=anim.GetRotationsAttr();keys=ra.GetTimeSamples();old=[ra.Get(t) for t in keys]
names={str(n).split('/')[-1]:i for i,n in enumerate(anim.GetJointsAttr().Get())};leg={'L_Thigh','L_Calf','L_Foot','L_ToeBase','R_Thigh','R_Calf','R_Foot','R_ToeBase'}
root=next(p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root));skel=next(p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton))
skel_names={str(n).split('/')[-1]:i for i,n in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())}
def joint_positions():
 c=UsdSkel.Cache();c.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);q=c.GetSkelQuery(UsdSkel.Skeleton(skel));result={}
 for t in (0,120,300,620,900,1240):
  worlds=UsdGeom.XformCache(t).GetLocalToWorldTransform(skel);j=q.ComputeJointSkelTransforms(t)
  result[t]={n:(j[skel_names[n]]*worlds).ExtractTranslation() for n in ('L_Foot','R_Foot','R_Hand','L_Hand')}
 return result
before_positions=joint_positions()
stable.apply(s)
assert ra.GetTimeSamples()==keys
for t,prev in zip(keys,old):
 now=ra.Get(t)
 for name,i in names.items():
  if name not in leg:assert now[i]==prev[i],('non-leg gesture changed',name,t)
assert any(ra.Get(t)[names['R_Foot']]!=prev[names['R_Foot']] for t,prev in zip(keys,old))
after_positions=joint_positions()
foot_motion=[]
for t in before_positions:
 for n in ('L_Hand','R_Hand'):assert (before_positions[t][n]-after_positions[t][n]).GetLength()<.001,(t,n)
 for n in ('L_Foot','R_Foot'):
  motion=(before_positions[t][n]-after_positions[t][n]).GetLength();foot_motion.append(motion);assert motion<1.5,(t,n,before_positions[t][n],after_positions[t][n])
assert max(foot_motion)>.05,foot_motion
vis=UsdGeom.Imageable(s.GetPrimAtPath(stable.SCREEN));panel=s.GetPrimAtPath(stable.SCREEN+'/Panel').GetAttribute('points')
def width(t):
 v=panel.Get(t);return (Gf.Vec3d(v[1])-Gf.Vec3d(v[0])).GetLength()
assert vis.ComputeVisibility(0)=='invisible' and vis.ComputeVisibility(620)=='inherited'
assert vis.ComputeVisibility(930)=='inherited' and vis.ComputeVisibility(992)=='inherited' and vis.ComputeVisibility(1100)=='invisible'
assert width(600)>180 and width(930)>180 and width(992)>180 and 0<width(1040)<180
assert s.GetPrimAtPath(stable.DRONE).GetAttribute('xformOp:translate').Get(930)[1]>s.GetPrimAtPath(stable.DRONE).GetAttribute('xformOp:translate').Get(620)[1]+100
cam=UsdGeom.Camera(s.GetPrimAtPath(stable.CAMERA)).GetCamera(0);proj=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for t in (620,800,930,992):
 for v in panel.Get(t):
  q=proj.Transform(Gf.Vec3d(v));assert abs(q[0])<1 and abs(q[1])<1,('screen out of primary camera',t,q)
for name in ('TransparentNavyGlass','ScreenCyan','ScreenText','AlertAmber'):
 a=s.GetPrimAtPath(stable.SCREEN+'/'+name+'/Surface').GetAttribute('inputs:opacity');assert not a.GetTimeSamples() and 0<a.Get()<=1
assert abs(s.GetPrimAtPath(stable.SCREEN+'/TransparentNavyGlass/Surface').GetAttribute('inputs:opacity').Get()-.26)<.001
for base in (stable.DRONE,stable.PATROL):
 for i in range(4):
  p=s.GetPrimAtPath(base+'/Blinking_Sensors_20261129/Lens_%d'%i);assert str(UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPath())==stable.MARK+'/AmberIndicator'
for path in (stable.DRONE+'/ForwardSensor',stable.PATROL+'/Sensor_Optic'):
 assert str(UsdShade.MaterialBindingAPI(s.GetPrimAtPath(path)).ComputeBoundMaterial()[0].GetPath())==stable.MARK+'/AmberIndicator'
shader=s.GetPrimAtPath(stable.MARK+'/AmberIndicator/Surface');v=[shader.GetAttribute('inputs:emissiveColor').Get(t)[0] for t in range(0,1241,5)]
assert min(v)>=.34 and max(v)-min(v)>.8
assert str(UsdShade.MaterialBindingAPI(s.GetPrimAtPath(stable.DRONE+'/LightStrip')).ComputeBoundMaterial()[0].GetPath())==stable.SCREEN+'/SteadyAmberTrim'
assert wa.GetTimeSamples()==water_keys and [wa.Get(t) for t in water_keys]==water_before
try:stable.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS stable transparent display through ascent, visible synchronized lamps, grounded idle and unchanged hand gestures')
