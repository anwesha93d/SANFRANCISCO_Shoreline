import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Gf,Vt
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as third
import lab_conversation_hologram_20261126 as prev
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
if not s.GetPrimAtPath(third.MARK):third.apply(s)
if not s.GetPrimAtPath(prev.MARK):prev.apply(s)
for sex in ('Male','Female'):
 person=s.GetPrimAtPath(prev.P.AppendChild('Researcher_'+sex));root=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));anim=UsdSkel.Animation(person.GetChild('StandingPose'));ids={str(j).split('/')[-1]:i for i,j in enumerate(anim.GetJointsAttr().Get())};t=150 if sex=='Male' else 465;side='R' if sex=='Male' else 'L';u=side+'_Upperarm';f=side+'_Forearm';h=side+'_Hand';base=Vt.QuatfArray(anim.GetRotationsAttr().Get(t));base[ids[u]]=base[ids[u]]*prev.rot((0,0,1),10 if sex=='Male' else -50)*prev.rot((1,0,0),-72 if sex=='Male' else -35)*prev.rot((1,0,0),45 if sex=='Male' else 35)*prev.rot((0,0,1),-30 if sex=='Male' else 50);base[ids[f]]=base[ids[f]]*prev.rot((1,0,0),-12 if sex=='Male' else 30)*prev.rot((1,0,0),40 if sex=='Male' else -40)
 xf=UsdGeom.XformCache(t);to_lab=xf.GetLocalToWorldTransform(skel)*xf.GetLocalToWorldTransform(s.GetPrimAtPath(prev.P)).GetInverse();res=[]
 for x in (-30,-15,0,15,30):
  for y in (-30,-15,0,15,30):
   for z in (-30,-15,0,15,30):
    q=Vt.QuatfArray(base);q[ids[h]]=q[ids[h]]*prev.rot((1,0,0),x)*prev.rot((0,1,0),y)*prev.rot((0,0,1),z);anim.GetRotationsAttr().Set(q,t)
    cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);j=cache.GetSkelQuery(UsdSkel.Skeleton(skel)).ComputeJointSkelTransforms(t)
    pt=lambda k:(j[ids[side+'_'+k]]*to_lab).ExtractTranslation()
    hand=pt('Hand');finger=pt('Index3');elbow=pt('Forearm');fore=hand-elbow;finger-=hand;cos=(fore*finger)/(fore.GetLength()*finger.GetLength());score=cos-.0007*(abs(x)+abs(y)+abs(z));res.append((score,cos,x,y,z,tuple(round(v,1) for v in finger)))
 for r in sorted(res,reverse=True)[:10]:print('WRIST',sex,r,flush=True)
