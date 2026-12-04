import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as third
import lab_conversation_hologram_20261126 as previous
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
if not s.GetPrimAtPath(third.MARK):third.apply(s)
if not s.GetPrimAtPath(previous.MARK):previous.apply(s)
for sex in ('Male','Female'):
 p=s.GetPrimAtPath(previous.P.AppendChild('Researcher_'+sex));root=next(x for x in Usd.PrimRange(p) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(root) if x.IsA(UsdSkel.Skeleton));cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);q=cache.GetSkelQuery(UsdSkel.Skeleton(skel));ids={str(j).split('/')[-1]:i for i,j in enumerate(UsdSkel.Skeleton(skel).GetJointsAttr().Get())};side='R' if sex=='Male' else 'L'
 for t in (0,100,150,230,300,400,465,545,610,720,1120):
  xf=UsdGeom.XformCache(t);to_lab=xf.GetLocalToWorldTransform(skel)*xf.GetLocalToWorldTransform(s.GetPrimAtPath(previous.P)).GetInverse();j=q.ComputeJointSkelTransforms(t)
  keys=['Upperarm','Forearm','Hand','Index1','Index2','Index3','Mid1','Mid3','Thumb3'];vals={k:tuple(round(v,1) for v in (j[ids[side+'_'+k]]*to_lab).ExtractTranslation()) for k in keys if side+'_'+k in ids}
  print('HAND',sex,t,vals,flush=True)
