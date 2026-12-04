import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import preview_cloud_research_floatmeter_20261126 as prev
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
prev.apply(s,prev.preflight(s))
for who in ('Researcher_Male','Researcher_Female'):
 person=s.GetPrimAtPath(prev.PODIUM.AppendChild(who));roots=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)]
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate)
 skels=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Skeleton)];sk=UsdSkel.Skeleton(skels[0]);q=cache.GetSkelQuery(sk)
 joints=sk.GetJointsAttr().Get();m=q.ComputeJointSkelTransforms(0);transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(sk.GetPrim())
 for i,j in enumerate(joints):
  if j.split('/')[-1] in ('Head','R_Upperarm','R_Forearm','R_Hand','L_Upperarm','L_Forearm','L_Hand'):
   print('JOINT',who,j.split('/')[-1],tuple(round(x,1) for x in (m[i]*transform).ExtractTranslation()),flush=True)
print('JOINT_INSPECTION_DONE',flush=True)
