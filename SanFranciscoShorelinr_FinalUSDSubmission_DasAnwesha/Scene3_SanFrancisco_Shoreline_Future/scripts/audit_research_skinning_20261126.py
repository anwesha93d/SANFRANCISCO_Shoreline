import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import waterfront_natural_motion_working_20261126 as motion
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for p in ('/Separate_Scientist_Podium_20261126','/Waterfront_Discussion_20261126'):s.Load(Sdf.Path(p))
motion.apply(s)
for name in ('Researcher_Male','Researcher_Female'):
 person=s.GetPrimAtPath(motion.PODIUM.AppendChild(name));roots=[p for p in Usd.PrimRange(person) if p.IsA(UsdSkel.Root)]
 if len(roots)!=1:raise RuntimeError('Unexpected skeleton root')
 root=roots[0];skel=[p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton)][0];mesh=[p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Mesh)][0]
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));mq=cache.GetSkinningQuery(mesh)
 for t in (0,60,240,640,1120):
  pts=UsdGeom.Mesh(mesh).GetPointsAttr().Get();transforms=sq.ComputeSkinningTransforms(Usd.TimeCode(t));assert mq.ComputeSkinnedPoints(transforms,pts,Usd.TimeCode(t))
  lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
  dims=[round(hi[i]-lo[i],3) for i in range(3)]
  print('SKIN_DIMS',name,t,dims,flush=True)
print('SKIN_INSPECTED',flush=True)
