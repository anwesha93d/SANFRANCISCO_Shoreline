import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom,UsdSkel
import waterfront_open_scene_rework_20261126 as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Concept_GoldenGate_LeverLift','/Floating_Rise_Thermometer_20261126','/Separate_Scientist_Podium_20261126','/Waterfront_Discussion_20261126','/SanFrancisco_City_Backdrop'):s.Load(Sdf.Path(p))
class Settings:
 def __init__(self):self.v={}
 def get(self,k):return self.v.get(k)
 def set(self,k,v):self.v[k]=v
 def destroy_item(self,k):self.v.pop(k,None)
settings=Settings();root=s.GetRootLayer();before=root.ExportToString();original=s.GetPrimAtPath(m.METER).GetAttribute('xformOp:translate').Get(0)
m.apply(s,settings)
assert abs(s.GetPrimAtPath(m.METER).GetAttribute('xformOp:translate').Get(0)[2]-original[2]-650)<.001
assert UsdGeom.Imageable(s.GetPrimAtPath(m.CLOUD)).ComputeVisibility()=='invisible'
assert all(UsdGeom.Imageable(s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_%02d'%i)).ComputeVisibility()=='invisible' for i in (1,2))
for group,name,pose in ((m.PODIUM,'Researcher_Male','StandingPose'),(m.PODIUM,'Researcher_Female','StandingPose'),(m.CROWD,'Observer_Male','Pose'),(m.CROWD,'Observer_Female','Pose')):
 person=s.GetPrimAtPath(group.AppendChild(name));a=UsdSkel.Animation(person.GetChild(pose));assert len(a.GetRotationsAttr().GetTimeSamples())>=300
 rootprim=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)][0];skel=[p for p in Usd.PrimRange(rootprim) if p.IsA(UsdSkel.Skeleton)][0];mesh=[p for p in Usd.PrimRange(rootprim) if p.IsA(UsdGeom.Mesh)][0]
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(rootprim),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));mq=cache.GetSkinningQuery(mesh)
 for t in (0,320,640,960,1240):
  pts=UsdGeom.Mesh(mesh).GetPointsAttr().Get();assert mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),pts,t)
  dims=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
  assert max(dims)<260 and max(dims)>120,(name,t,dims)
 print('SKIN_PASS',name,flush=True)
assert settings.get('/rtx/fog/enabled') is True
print('PASS framing, fixed bridge, old shapes hidden, character skin, renderer setting contract; RTX appearance not verified',flush=True)
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS exact stage restoration',flush=True)
class FailOnce(Settings):
 def __init__(self):super().__init__();self.n=0;self.v={'/rtx/fog/enabled':False}
 def set(self,k,v):
  self.n+=1
  if self.n==3:raise RuntimeError('injected renderer failure')
  super().set(k,v)
failed=FailOnce()
try:m.apply(s,failed)
except RuntimeError as e:assert 'injected renderer failure' in str(e)
else:raise AssertionError('Expected renderer failure was not raised')
assert root.ExportToString()==before and failed.v=={'/rtx/fog/enabled':False}
print('PASS scene and renderer settings restored after injected failure',flush=True)
