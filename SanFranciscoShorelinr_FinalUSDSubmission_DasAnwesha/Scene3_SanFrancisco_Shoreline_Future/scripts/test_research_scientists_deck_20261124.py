import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,UsdShade,Sdf
import research_scientists_deck_20261124 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):
 s.Load(Sdf.Path(path))
root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s);print('PLAN HEIGHTS',plan['heights'],flush=True)
m.apply(s,plan)
g=s.GetPrimAtPath(m.GROUP);assert g
move=UsdGeom.Xformable(g).GetOrderedXformOps()[0].GetAttr();assert len(move.GetTimeSamples())==9
for frame in (0,310,620,930,1120,1240):
 top=m._bounds(s,m.DECK,frame).GetMax()[1]
 assert abs(move.Get(frame)[1]-top)<.05,(frame,move.Get(frame)[1],top)
for sex in ('Male','Female'):
 p=s.GetPrimAtPath(m.GROUP.AppendChild('Researcher_'+sex));assert p
 actor=s.GetPrimAtPath(p.GetPath().AppendChild('Character'));skels=[x for x in Usd.PrimRange(actor) if x.IsA(UsdSkel.Skeleton)];assert len(skels)==1
 a=UsdSkel.BindingAPI(skels[0]).GetAnimationSourceRel().GetTargets();assert a==[p.GetPath().AppendChild('StandingPose')]
 anim=UsdSkel.Animation(s.GetPrimAtPath(a[0]));assert anim.GetRotationsAttr().Get() and not anim.GetRotationsAttr().GetTimeSamples()
 assert any(x.IsA(UsdGeom.Mesh) for x in Usd.PrimRange(actor))
 roots=[x for x in Usd.PrimRange(actor) if x.IsA(UsdSkel.Root)];assert len(roots)==1
 cache=UsdSkel.Cache();assert cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate)
 skel=UsdSkel.Skeleton(skels[0]);q=cache.GetSkelQuery(skel);names=list(map(str,skel.GetJointsAttr().Get()))
 for t in (0,620,1240):
  world=q.ComputeJointWorldTransforms(UsdGeom.XformCache(Usd.TimeCode(t)))
  for side in ('L','R'):
   hand=next(i for i,n in enumerate(names) if n.endswith('/'+side+'_Hand'))
   shoulder=next(i for i,n in enumerate(names) if n.endswith('/'+side+'_Upperarm'))
   assert world[shoulder].ExtractTranslation()[1]-world[hand].ExtractTranslation()[1]>20,(sex,side,t)
assert plan['helper']._snapshot(s)==plan['snapshot']
try:m.preflight(s);raise AssertionError('Expected duplicate check')
except RuntimeError as e:assert 'already present' in str(e)
m.rollback(s,plan);assert root.ExportToString()==before
plan=m.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,plan);raise AssertionError('Expected error')
except RuntimeError as e:assert 'animation changed unexpectedly' in str(e),str(e)
assert root.ExportToString()==before
print('PASS research deck, two posed locally referenced people, sync, clearance, duplicate guard and rollback',flush=True)
