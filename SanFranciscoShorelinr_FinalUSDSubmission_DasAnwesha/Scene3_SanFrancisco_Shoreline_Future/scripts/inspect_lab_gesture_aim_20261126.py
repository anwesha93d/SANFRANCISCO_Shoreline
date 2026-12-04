import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Gf,Vt
import lab_conversation_hologram_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone);s.Load('/Separate_Scientist_Podium_20261126')
person=s.GetPrimAtPath(m.P.AppendChild('Researcher_Female'));root=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));anim=UsdSkel.Animation(person.GetChild('StandingPose'));names={str(j).split('/')[-1]:i for i,j in enumerate(anim.GetJointsAttr().Get())};t=465;original=Vt.QuatfArray(anim.GetRotationsAttr().Get(t));xf=UsdGeom.XformCache(t);to_lab=xf.GetLocalToWorldTransform(skel)*xf.GetLocalToWorldTransform(s.GetPrimAtPath(m.P)).GetInverse();res=[]
for x in (35,50,65,80):
 for z in (-50,-25,0,25,50,75):
  for fx in (-30,0,30):
   for fz in (-30,0,30):
    q=Vt.QuatfArray(original);q[names['L_Upperarm']]=q[names['L_Upperarm']]*m.rot((1,0,0),x)*m.rot((0,0,1),z);q[names['L_Forearm']]=q[names['L_Forearm']]*m.rot((1,0,0),fx)*m.rot((0,0,1),fz);anim.GetRotationsAttr().Set(q,t)
    cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);j=cache.GetSkelQuery(UsdSkel.Skeleton(skel)).ComputeJointSkelTransforms(t);hand=(j[names['L_Hand']]*to_lab).ExtractTranslation();elbow=(j[names['L_Forearm']]*to_lab).ExtractTranslation();target=Gf.Vec3d(10,110,65)-hand;v=hand-elbow;score=(target*v)/(target.GetLength()*v.GetLength())
    if hand[1]>95 and hand[1]<145:res.append((score,x,z,fx,fz,tuple(round(u,1) for u in hand)))
for v in sorted(res,reverse=True)[:15]:print('AIM',v,flush=True)
