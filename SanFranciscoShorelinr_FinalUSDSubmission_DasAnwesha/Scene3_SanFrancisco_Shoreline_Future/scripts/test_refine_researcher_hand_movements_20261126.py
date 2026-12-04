import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdSkel
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as third
import lab_conversation_hologram_20261126 as previous
import refine_researcher_hand_movements_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
if not s.GetPrimAtPath(third.MARK):third.apply(s)
if not s.GetPrimAtPath(previous.MARK):previous.apply(s)
layer=s.GetRootLayer();before=layer.ExportToString();timeline=[0,80,150,230,330,400,465,545,650,720,1120,1240]
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');water_before=[water.Get(t) for t in timeline]
scan=s.GetPrimAtPath(previous.GLOBE.AppendChild('AnimatedScan_20261126')).GetAttribute('xformOp:translate');scan_before=[scan.Get(t) for t in timeline]
others={}
for sex in ('Male','Female'):
 anim=UsdSkel.Animation(s.GetPrimAtPath(m.P.AppendPath('Researcher_'+sex+'/StandingPose')));names={str(j).split('/')[-1]:i for i,j in enumerate(anim.GetJointsAttr().Get())};attrs=anim.GetRotationsAttr();others[sex]=[(attrs.Get(t)[names['Head']],attrs.Get(t)[names['JawRoot']]) for t in timeline]
m.apply(s)
assert [water.Get(t) for t in timeline]==water_before and [scan.Get(t) for t in timeline]==scan_before
for sex in ('Male','Female'):
 person=s.GetPrimAtPath(m.P.AppendChild('Researcher_'+sex));root=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));mesh=next(x for x in Usd.PrimRange(root) if x.IsA(UsdGeom.Mesh));cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));mq=cache.GetSkinningQuery(mesh);names={str(j).split('/')[-1]:i for i,j in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())};side='R' if sex=='Male' else 'L';anim=UsdSkel.Animation(person.GetChild('StandingPose'));assert others[sex]==[(anim.GetRotationsAttr().Get(t)[names['Head']],anim.GetRotationsAttr().Get(t)[names['JawRoot']]) for t in timeline]
 previous_hand=None;peak=150 if sex=='Male' else 465
 for t in range(0,1241,10):
  xf=UsdGeom.XformCache(t);to_lab=xf.GetLocalToWorldTransform(skel)*xf.GetLocalToWorldTransform(s.GetPrimAtPath(m.P)).GetInverse();j=sq.ComputeJointSkelTransforms(t)
  pos=lambda name:(j[names[name]]*to_lab).ExtractTranslation()
  hand=pos(side+'_Hand');head=pos('Head');elbow=pos(side+'_Forearm');finger=pos(side+'_Index3')
  assert (hand-head).GetLength()>25,(sex,t,'hand near head')
  if previous_hand is not None:assert (hand-previous_hand).GetLength()<12,(sex,t,'jerky hand movement')
  previous_hand=hand
  if -55<finger[0]<65 and 30<finger[2]<210:assert finger[1]>88,(sex,t,'finger meets table')
  if t in (150,230) and sex=='Male' or t in (470,540) and sex=='Female':
   fore=hand-elbow;fing=finger-hand;alignment=(fore*fing)/(fore.GetLength()*fing.GetLength());target=Gf.Vec3d(10,110,65)-hand;aim=(fore*target)/(fore.GetLength()*target.GetLength());assert alignment>.9 and aim>.75,(sex,t,alignment,aim)
   print('PEAK',sex,t,'wrist_alignment',round(alignment,3),'display_aim',round(aim,3),flush=True)
  if t in (0,150,470,720,1240):
   pts=UsdGeom.Mesh(mesh).GetPointsAttr().Get();assert mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),pts,t)
   dims=[max(v[i] for v in pts)-min(v[i] for v in pts) for i in range(3)];assert all(math.isfinite(v) for v in dims) and 120<max(dims)<220 and min(dims)>12,(sex,t,dims)
 print('PASS',sex,'wrist alignment, smooth movement, hand clearance, and skinned poses',flush=True)
print('PASS other body motion, water and hologram animation preserved',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate run not rejected')
assert layer.ImportFromString(before) and layer.ExportToString()==before
oldrot=m.rot;count=[0]
def fail(axis,degrees):
 count[0]+=1
 if count[0]>30:raise RuntimeError('injected late failure')
 return oldrot(axis,degrees)
m.rot=fail
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('expected failure')
assert layer.ExportToString()==before
print('PASS duplicate protection and exact rollback',flush=True)
