import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import research_scientists_deck_20261124 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
m.apply(s,m.preflight(s))
for sex in ('Male','Female'):
 p=s.GetPrimAtPath(m.GROUP.AppendChild('Researcher_'+sex));actor=s.GetPrimAtPath(p.GetPath().AppendChild('Character'))
 for prim in Usd.PrimRange(actor):
  if prim.IsA(UsdSkel.Root) or prim.IsA(UsdSkel.Skeleton):print('SKEL',sex,prim.GetPath(),prim.GetTypeName(),flush=True)
 cache=UsdSkel.Cache()
 for prim in Usd.PrimRange(actor):
  if prim.IsA(UsdSkel.Root):
   print('POPULATE',cache.Populate(UsdSkel.Root(prim),Usd.PrimDefaultPredicate),flush=True)
   for sub in Usd.PrimRange(prim):
    if sub.IsA(UsdSkel.Skeleton):
     sk=UsdSkel.Skeleton(sub);q=cache.GetSkelQuery(sk);print('QUERY',q,'ANIM',q.GetAnimQuery(),flush=True)
     a=q.ComputeJointLocalTransforms(Usd.TimeCode(0));r=sk.GetRestTransformsAttr().Get()
     changed=[(i,str(name)) for i,name in enumerate(sk.GetJointsAttr().Get()) if a and i<len(r) and not a[i].GetInverse().IsClose(r[i].GetInverse(),.01)] if False else [(i,str(name)) for i,name in enumerate(sk.GetJointsAttr().Get()) if a and i<len(r) and a[i]!=r[i]]
     print('POSE_CHANGED',len(changed),changed[0:15],flush=True)
     matrices=q.ComputeSkinningTransforms(Usd.TimeCode(0))
     world=q.ComputeJointWorldTransforms(UsdGeom.XformCache(Usd.TimeCode(0)))
     names=list(map(str,sk.GetJointsAttr().Get()))
     for side in ('L','R'):
      h=next(i for i,n in enumerate(names) if n.endswith('/'+side+'_Hand'))
      sh=next(i for i,n in enumerate(names) if n.endswith('/'+side+'_Upperarm'))
      print('HAND_BELOW_SHOULDER',sex,side,round(world[sh].ExtractTranslation()[1]-world[h].ExtractTranslation()[1],2),flush=True)
     for mesh in Usd.PrimRange(prim):
      if mesh.IsA(UsdGeom.Mesh):
       query=cache.GetSkinningQuery(mesh);points=UsdGeom.Mesh(mesh).GetPointsAttr().Get()
       print('SKINQUERY',query,'POINTS',len(points),'MATRIX',len(matrices),flush=True)
       for args in ((matrices,points,Usd.TimeCode(0)),(matrices,points)):
        try:
         result=query.ComputeSkinnedPoints(*args);print('SKINRESULT',type(result),str(result)[:300],flush=True)
         break
        except Exception as e:print('SKINERROR',str(e)[:500],flush=True)
print('PASS USD SKELETON QUERY',flush=True)
