import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdSkel
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as third
import lab_conversation_hologram_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
if not s.GetPrimAtPath(third.MARK):third.apply(s)
layer=s.GetRootLayer();before=layer.ExportToString();water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');water_before=[water.Get(t) for t in (0,320,640,960,1240)]
male=s.GetPrimAtPath(m.P.AppendPath('Researcher_Male/StandingPose'));oldrot=UsdSkel.Animation(male).GetRotationsAttr().Get(0)
m.apply(s)
assert [water.Get(t) for t in (0,320,640,960,1240)]==water_before
for sex in ('Male','Female'):
 person=s.GetPrimAtPath(m.P.AppendChild('Researcher_'+sex));root=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));mesh=next(x for x in Usd.PrimRange(root) if x.IsA(UsdGeom.Mesh));cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));mq=cache.GetSkinningQuery(mesh);names={str(j).split('/')[-1]:i for i,j in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())};positions={}
 for t in (0,150,230,330,465,545,650,720,1120,1240):
  xf=UsdGeom.XformCache(t);to_lab=xf.GetLocalToWorldTransform(skel)*xf.GetLocalToWorldTransform(s.GetPrimAtPath(m.P)).GetInverse();j=sq.ComputeJointSkelTransforms(t);hand='R_Hand' if sex=='Male' else 'L_Hand';positions[t]=(j[names[hand]]*to_lab).ExtractTranslation();head=(j[names['Head']]*to_lab).ExtractTranslation()
  assert (positions[t]-head).GetLength()>25,('hand near face',sex,t)
  if t in (0,150,465,720,1240):
   points=UsdGeom.Mesh(mesh).GetPointsAttr().Get();assert mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),points,t)
   dims=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)];assert all(math.isfinite(d) for d in dims) and 120<max(dims)<220 and min(dims)>12,(sex,t,dims)
  elbow=(j[names['R_Forearm' if sex=='Male' else 'L_Forearm']]*to_lab).ExtractTranslation()
  d=Gf.Vec3d(10,110,65)-positions[t];fore=positions[t]-elbow;aim=(d*fore)/(d.GetLength()*fore.GetLength())
  if (sex=='Male' and t in (150,230)) or (sex=='Female' and t in (465,545)):assert aim>.65,(sex,t,aim)
  print('CHECK',sex,t,tuple(round(v,1) for v in positions[t]),'aim',round(aim,3),flush=True)
 assert (positions[150]-positions[0]).GetLength()>15 if sex=='Male' else (positions[465]-positions[330]).GetLength()>10
 print('PASS',sex,'animated gesture, hands clear of head, valid skinned body',flush=True)
assert UsdSkel.Animation(male).GetRotationsAttr().Get(0)!=oldrot
scan=s.GetPrimAtPath(m.GLOBE.AppendChild('AnimatedScan_20261126')).GetAttribute('xformOp:translate');orbit=s.GetPrimAtPath(m.GLOBE.AppendChild('OrbitAccent_20261126')).GetAttribute('xformOp:rotateY');assert scan.Get(0)!=scan.Get(90) and orbit.Get(0)!=orbit.Get(90)
for t in range(0,1241,80):
 third.assert_clear(s,t)
 graph=UsdGeom.BasisCurves(s.GetPrimAtPath(third.LAB.AppendChild('ProjectionCurve'))).GetPointsAttr().Get(t)
 graph_right=max(p[0] for p in third.screen_projection(s,third.LAB.AppendChild('ProjectionCurve'),graph,t))
 for path in (m.GLOBE.AppendPath('AnimatedScan_20261126/BrightScan'),m.GLOBE.AppendPath('OrbitAccent_20261126/OrbitArcs')):
  curve=UsdGeom.BasisCurves(s.GetPrimAtPath(path));left=min(p[0] for p in third.screen_projection(s,path,curve.GetPointsAttr().Get(t),t));assert graph_right<left-.004,(t,path,graph_right,left)
print('PASS scan, orbit, graph separation, and water animation',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate run not rejected')
assert layer.ImportFromString(before) and layer.ExportToString()==before
oldmaterial=m.material
def fail(*args):raise RuntimeError('injected late failure')
m.material=fail
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('expected a late failure')
assert layer.ExportToString()==before
print('PASS duplicate guard and complete restoration after late failure',flush=True)
