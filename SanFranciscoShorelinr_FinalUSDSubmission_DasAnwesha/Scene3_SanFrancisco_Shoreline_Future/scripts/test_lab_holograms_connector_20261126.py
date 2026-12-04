import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdSkel
import future_research_lab_open_scene_20261126 as prior
import research_lab_holograms_connector_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(prior.LAB):prior.apply(s)
layer=s.GetRootLayer();before=layer.ExportToString()
water=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');w=[water.Get(t) for t in m.FRAMES]
m.build(s)
assert w==[water.Get(t) for t in m.FRAMES]
assert s.GetPrimAtPath(m.HOLO.AppendPath('Globe/Grid'))
screen=m.prim(s,m.STATION.AppendChild('InstrumentScreen'));assert float(screen.GetAttribute('xformOp:translate').Get()[1])+float(screen.GetAttribute('xformOp:scale').Get()[1])/2<130
for t in m.FRAMES:
 mesh=UsdGeom.Mesh(m.prim(s,m.ROOT.AppendChild('Gangway')));pts=mesh.GetPointsAttr().Get(t);assert len(pts)==8
 a=(Gf.Vec3d(pts[0])+Gf.Vec3d(pts[1]))*.5;b=(Gf.Vec3d(pts[2])+Gf.Vec3d(pts[3]))*.5
 db=m.bounds(s,m.DECK,t);pb=m.bounds(s,m.P.AppendPath('Deck/Platform'),t)
 assert abs(a[1]-pb.GetMax()[1])<.1 and abs(b[1]-db.GetMax()[1])<.1
 assert 150<(a-b).GetLength()<2100
 for i in range(3):
  rail=m.bounds(s,m.ROOT.AppendChild('WaterfrontRail_%d'%i),t)
  assert rail.GetMax()[0]<191 and rail.GetMin()[0]<-250
print('PASS monitor lowered, gangway attached at all 16 times, rail openings, water curve preserved',flush=True)
for name in ('Researcher_Male','Researcher_Female'):
 anim=UsdSkel.Animation(m.prim(s,m.P.AppendPath(name+'/StandingPose')))
 assert len(anim.GetRotationsAttr().GetTimeSamples())>5
print('PASS existing scientist animation remains present',flush=True)
person=m.prim(s,m.P.AppendChild('Researcher_Male'));skelroot=next(p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root));skel=next(p for p in Usd.PrimRange(skelroot) if p.IsA(UsdSkel.Skeleton));skelcache=UsdSkel.Cache();skelcache.Populate(UsdSkel.Root(skelroot),Usd.PrimDefaultPredicate);query=skelcache.GetSkelQuery(UsdSkel.Skeleton(skel));idx=next(i for i,j in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get()) if str(j).split('/')[-1]=='Head')
for t in m.FRAMES:
 wc=UsdGeom.XformCache(t);hp=(query.ComputeJointSkelTransforms(t)[idx]*wc.GetLocalToWorldTransform(skel)).ExtractTranslation();cam=UsdGeom.Camera(m.prim(s,m.CAM)).GetCamera(t);view=cam.frustum.ComputeViewMatrix();projection=cam.frustum.ComputeProjectionMatrix()
 def project(p):
  q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection;return (q[0]/q[3],q[1]/q[3])
 head=project(hp);bb=m.bounds(s,m.STATION.AppendChild('InstrumentScreen'),t);lo,hi=bb.GetMin(),bb.GetMax();corners=[project((x,y,z)) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
 assert not (min(p[0] for p in corners)-.005<=head[0]<=max(p[0] for p in corners)+.005 and min(p[1] for p in corners)-.005<=head[1]<=max(p[1] for p in corners)+.005),'Monitor overlaps male head at frame '+str(t)
print('PASS camera projection clears male head at all 16 times',flush=True)
try:m.build(s)
except RuntimeError:pass
else:raise AssertionError('duplicate was not rejected')
assert layer.ImportFromString(before) and layer.ExportToString()==before
old=m.bounds
def injected(stage,path,t):
 if stage.GetPrimAtPath(m.ROOT) and path==m.DECK:raise RuntimeError('injected late failure')
 return old(stage,path,t)
m.bounds=injected
try:m.build(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('expected a failure')
assert layer.ExportToString()==before
print('PASS duplicate protection and exact rollback',flush=True)
