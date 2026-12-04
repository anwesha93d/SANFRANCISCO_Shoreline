import os
from pxr import Usd,UsdGeom,UsdSkel,UsdShade,Gf
import future_stable_alert_drone_lights_scientist_idle as prior
import future_lightweight_alert_playback_idle_repair as repair
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone);s.Load('/Separate_Scientist_Podium_20261126')
if os.environ.get('APPLY_PRIOR') and not s.GetPrimAtPath(prior.MARK):prior.apply(s)
person=s.GetPrimAtPath(repair.MALE);pose=UsdSkel.Animation(s.GetPrimAtPath(repair.MALE+'/StandingPose'));ra=pose.GetRotationsAttr();pk=ra.GetTimeSamples();old=[ra.Get(t) for t in pk];names={str(n).split('/')[-1]:i for i,n in enumerate(pose.GetJointsAttr().Get())}
leg={'L_Thigh','L_Calf','L_Foot','L_ToeBase','R_Thigh','R_Calf','R_Foot','R_ToeBase'}
root=next(p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root));skel=next(p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton));skids={str(n).split('/')[-1]:i for i,n in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())}
def positions():
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);query=cache.GetSkelQuery(UsdSkel.Skeleton(skel));out={}
 for t in (0,120,300,620,900,1240):
  matrix=UsdGeom.XformCache(t).GetLocalToWorldTransform(skel);x=query.ComputeJointSkelTransforms(t);out[t]={n:(x[skids[n]]*matrix).ExtractTranslation() for n in ('L_Foot','R_Foot','L_Hand','R_Hand')}
 return out
before=positions();source=s.GetPrimAtPath(repair.SCREEN+'/Panel').GetAttribute('points').Get(620)
wa=s.GetPrimAtPath(repair.WATER).GetAttribute('xformOp:translate');wk=wa.GetTimeSamples();wv=[wa.Get(t) for t in wk];fps=s.GetTimeCodesPerSecond();end=s.GetEndTimeCode()
repair.apply(s)
assert s.GetTimeCodesPerSecond()==fps and s.GetEndTimeCode()==end and wa.GetTimeSamples()==wk and [wa.Get(t) for t in wk]==wv
for t,q in zip(pk,old):
 now=ra.Get(t)
 for n,i in names.items():
  if n not in leg:assert q[i]==now[i],('scientist gesture changed',t,n)
assert any(ra.Get(t)[names['R_Foot']]!=q[names['R_Foot']] for t,q in zip(pk,old))
after=positions();foot_motion=[]
for t in before:
 for n in ('L_Hand','R_Hand'):assert (before[t][n]-after[t][n]).GetLength()<.001
 for n in ('L_Foot','R_Foot'):
  d=(before[t][n]-after[t][n]).GetLength();foot_motion.append(d);assert d<2.5,(t,n,d)
assert max(foot_motion)>.05
for name in ('Panel','ScreenFrame','Lettering','InterfaceDetails'):
 oldprim=s.GetPrimAtPath(repair.SCREEN+'/'+name);assert UsdGeom.Imageable(oldprim).ComputeVisibility(620)=='invisible'
 newprim=s.GetPrimAtPath(repair.MARK+'/ScreenRig/'+name);assert newprim and not newprim.GetAttribute('points').GetTimeSamples()
rig=s.GetPrimAtPath(repair.MARK+'/ScreenRig');assert len(rig.GetAttribute('xformOp:transform').GetTimeSamples())>200
new=s.GetPrimAtPath(repair.MARK+'/ScreenRig/Panel');local=new.GetAttribute('points').Get();m=UsdGeom.XformCache(620).GetLocalToWorldTransform(new)
for i in range(4):
 actual=m.Transform(Gf.Vec3d(local[i]));expected=Gf.Vec3d(source[i]);assert (actual-expected).GetLength()<.15,('screen geometry changed at full size',i,actual,expected,actual-expected)
vis=UsdGeom.Imageable(rig);assert vis.ComputeVisibility(0)=='invisible' and vis.ComputeVisibility(620)=='inherited' and vis.ComputeVisibility(930)=='inherited' and vis.ComputeVisibility(992)=='inherited' and vis.ComputeVisibility(1100)=='invisible'
shader=s.GetPrimAtPath(repair.MARK+'/ClearlyVisibleAmber/Surface');em=shader.GetAttribute('inputs:emissiveColor');v=[em.Get(t)[0] for t in range(0,1241,5)];assert min(v)>.25 and max(v)-min(v)>1
for base in (repair.DRONE,repair.PATROL):
 for i in range(4):
  p=s.GetPrimAtPath(base+'/Blinking_Sensors_20261129/Lens_%d'%i);assert str(UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPath())==repair.MARK+'/ClearlyVisibleAmber'
assert str(UsdShade.MaterialBindingAPI(s.GetPrimAtPath(repair.DRONE+'/LightStrip')).ComputeBoundMaterial()[0].GetPath())==repair.SCREEN+'/SteadyAmberTrim'
print('PASS lightweight static screen, continuous ascent visibility, always-visible synchronized lamps, planted idle and unchanged hands; prior=',bool(os.environ.get('APPLY_PRIOR')))
