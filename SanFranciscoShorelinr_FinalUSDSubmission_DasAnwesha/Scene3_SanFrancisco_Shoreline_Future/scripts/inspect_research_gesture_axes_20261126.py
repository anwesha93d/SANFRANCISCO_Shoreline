import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf,Gf,Vt
import preview_cloud_research_floatmeter_20261126 as prev
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for x in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(x))
prev.apply(s,prev.preflight(s))
person=s.GetPrimAtPath(prev.PODIUM.AppendChild('Researcher_Male'));root=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)][0];skel=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Skeleton)][0]
anim=UsdSkel.Animation(person.GetChild('StandingPose'));joints=anim.GetJointsAttr().Get();base=anim.GetRotationsAttr().Get()
ids={j.split('/')[-1]:i for i,j in enumerate(joints)}
def hand():
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate)
 q=cache.GetSkelQuery(UsdSkel.Skeleton(skel));x=q.ComputeJointSkelTransforms(0)[ids['R_Hand']]*UsdGeom.XformCache(0).GetLocalToWorldTransform(skel)
 return tuple(round(v,1) for v in x.ExtractTranslation())
print('GESTURE_BASE',hand(),flush=True)
for joint in ('R_Upperarm','R_Forearm'):
 for label,axis in (('x',Gf.Vec3d(1,0,0)),('y',Gf.Vec3d(0,1,0)),('z',Gf.Vec3d(0,0,1))):
  for angle in (-60.,-30.,30.,60.):
   v=Vt.QuatfArray(base);i=ids[joint];v[i]=v[i]*Gf.Quatf(Gf.Rotation(axis,angle).GetQuat());anim.GetRotationsAttr().Set(v,0)
   print('GESTURE',joint,label,angle,hand(),flush=True)
print('GESTURE_AXIS_INSPECTION_DONE',flush=True)
