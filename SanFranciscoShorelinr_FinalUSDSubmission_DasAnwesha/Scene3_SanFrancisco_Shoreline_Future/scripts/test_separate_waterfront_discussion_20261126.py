import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel
import separate_waterfront_discussion_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in (m.ROOT,m.WALKERS,'/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/World/Water'):s.Load(p)
layer=s.GetRootLayer();before=layer.ExportToString();people=[s.GetPrimAtPath(m.ROOT.AppendChild('Observer_'+x)) for x in ('Male','Female')];walkers=[p for p in s.GetPrimAtPath(m.WALKERS).GetChildren() if p.GetName().startswith('Person_')];sample=(0,160,320,480,640,800,960,1120,1240)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');watervals=[water.Get(t) for t in sample];poses=[];rotations=[]
for p in people:
 a=UsdSkel.Animation(p.GetChild('Pose'));poses.append([(a.GetTranslationsAttr().Get(t),a.GetRotationsAttr().Get(t),a.GetScalesAttr().Get(t)) for t in sample]);rotations.append([p.GetAttribute('xformOp:rotateY').Get(t) for t in sample])
walkbefore=[[UsdGeom.XformCache(t).GetLocalToWorldTransform(p) for t in sample] for p in walkers]
m.apply(s)
assert watervals==[water.Get(t) for t in sample] and walkbefore==[[UsdGeom.XformCache(t).GetLocalToWorldTransform(p) for t in sample] for p in walkers]
for i,p in enumerate(people):
 a=UsdSkel.Animation(p.GetChild('Pose'));assert poses[i]==[(a.GetTranslationsAttr().Get(t),a.GetRotationsAttr().Get(t),a.GetScalesAttr().Get(t)) for t in sample]
 assert all(abs((p.GetAttribute('xformOp:rotateY').Get(t)-rotations[i][j])-(-26 if i==0 else -34))<.001 for j,t in enumerate(sample))
min_dist=1e9
for t in range(0,1241):
 cache=UsdGeom.XformCache(t);positions=[cache.GetLocalToWorldTransform(p).ExtractTranslation() for p in people]
 for w in walkers:
  q=cache.GetLocalToWorldTransform(w).ExtractTranslation()
  min_dist=min(min_dist,*(math.hypot(q[0]-v[0],q[2]-v[2]) for v in positions))
 if t%10==0:
  bc=UsdGeom.BBoxCache(t,['default','render','proxy'],useExtentsHint=False);a,b=[m.bbox(bc,p) for p in people];assert not m.overlap_xz(a,b),(t,'observers overlap')
  for seat in m.BENCHES:
   box=m.bbox(bc,s.GetPrimAtPath(seat));assert not m.overlap_xz(a,box) and not m.overlap_xz(b,box),(t,'bench')
  deck=m.bbox(bc,s.GetPrimAtPath(m.DECK));graph=m.bbox(bc,s.GetPrimAtPath(m.GRAPH))
  for box in (a,b):assert box.GetMin()[0]>deck.GetMin()[0]+15 and box.GetMax()[0]<deck.GetMax()[0]-15 and box.GetMax()[2]<deck.GetMax()[2]-24 and box.GetMin()[2]>graph.GetMax()[2]+30,(t,'deck/graph')
assert min_dist>150
print('PASS: observers separated from walkers at every frame; nearest centers %.1f cm'%min_dist,flush=True)
print('PASS: sampled body bounds clear each other, benches, graph, and railing; vertical and pose animation preserved',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate action should fail')
assert layer.ImportFromString(before) and layer.ExportToString()==before
oldbbox=m.bbox
def injected(cache,p):
 if s.GetPrimAtPath(m.MARK):raise RuntimeError('injected late failure')
 return oldbbox(cache,p)
m.bbox=injected
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('Expected late failure')
assert layer.ExportToString()==before
print('PASS: duplicate guard and full restoration',flush=True)
