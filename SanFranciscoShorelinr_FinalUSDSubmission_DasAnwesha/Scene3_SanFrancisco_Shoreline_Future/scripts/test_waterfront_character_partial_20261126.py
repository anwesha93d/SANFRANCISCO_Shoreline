import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import preview_cloud_research_floatmeter_20261126 as previous
import waterfront_character_partial_20261126 as new
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
previous.apply(s,previous.preflight(s));before=s.GetRootLayer().ExportToString();new.apply(s)
for group,name,pose in ((new.PODIUM,'Researcher_Male','StandingPose'),(new.PODIUM,'Researcher_Female','StandingPose'),(new.CROWD,'Observer_Male','Pose'),(new.CROWD,'Observer_Female','Pose')):
 person=s.GetPrimAtPath(group.AppendChild(name));a=UsdSkel.Animation(person.GetChild(pose));rots=a.GetRotationsAttr()
 assert len(rots.GetTimeSamples())==63
 joints=a.GetJointsAttr().Get();idx={str(j).split('/')[-1]:i for i,j in enumerate(joints)}
 assert any(rots.Get(0)[idx['R_Upperarm']]!=rots.Get(t)[idx['R_Upperarm']] for t in (60,120,180))
 assert any(rots.Get(0)[idx['Head']]!=rots.Get(t)[idx['Head']] for t in (60,120,180))
 root=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)][0]
 skel=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Skeleton)][0]
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);q=cache.GetSkelQuery(UsdSkel.Skeleton(skel))
 ids={str(j).split('/')[-1]:i for i,j in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())}
 hand0=q.ComputeJointSkelTransforms(0)[ids['R_Hand']].ExtractTranslation()
 travel=max((hand0-q.ComputeJointSkelTransforms(t)[ids['R_Hand']].ExtractTranslation()).GetLength() for t in (60,120,180))
 assert travel>0.1
 print('GESTURE_JOINT_PASS',name,round(travel,2),flush=True)
assert s.GetRootLayer().ImportFromString(before) and s.GetRootLayer().ExportToString()==before
print('PARTIAL_PASS characters are animated and rollback is exact; appearance not visually verified',flush=True)
