import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import future_research_lab_open_scene_20261126 as m
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for p in ('/World/Water','/Separate_Scientist_Podium_20261126'):s.Load(Sdf.Path(p))
m.apply(s)
for name in ('Male','Female'):
 person=s.GetPrimAtPath(m.PODIUM.AppendChild('Researcher_'+name));skelroot=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)][0];skel=[p for p in Usd.PrimRange(skelroot) if p.IsA(UsdSkel.Skeleton)][0]
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(skelroot),Usd.PrimDefaultPredicate);q=cache.GetSkelQuery(UsdSkel.Skeleton(skel));joint=UsdSkel.Skeleton(skel).GetJointsAttr().Get();ids={str(j).split('/')[-1]:i for i,j in enumerate(joint)}
 for t in (0,160,320,480,640,800,960,1120):
  world=UsdGeom.XformCache(t);inverse=world.GetLocalToWorldTransform(s.GetPrimAtPath(m.PODIUM)).GetInverse();to_lab=world.GetLocalToWorldTransform(skel)*inverse;j=q.ComputeJointSkelTransforms(t)
  pts={k:tuple(round(x,1) for x in (j[ids[k]]*to_lab).ExtractTranslation()) for k in ('L_Hand','R_Hand','Head')}
  print('LAB_PERSON',name,t,pts,flush=True)
print('LAB_WORK_MOTION_INSPECTED',flush=True)
