import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,UsdShade
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/Waterfront_Discussion_20261126','/Separate_Scientist_Podium_20261126'):s.Load(p)
deck=s.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
for name in ('Male','Female'):
 actor=s.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+name);root=next(p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root));skel=next(p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton));mesh=next(p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Mesh));cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));mq=cache.GetSkinningQuery(mesh);geom=UsdGeom.Mesh(mesh);orig=geom.GetPointsAttr().Get();out=[]
 print('ACTOR',name,'mesh',mesh.GetPath(),'faces',len(geom.GetFaceVertexCountsAttr().Get()),'material',UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0].GetPath(),flush=True)
 for t in range(0,1241,20):
  points=type(orig)(orig);assert mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),points,t)
  mat=UsdGeom.XformCache(t).GetLocalToWorldTransform(mesh);bottom=min(mat.Transform(p)[1] for p in points);floor=UsdGeom.BBoxCache(t,['default','render','proxy']).ComputeWorldBound(deck).ComputeAlignedRange().GetMax()[1];out.append((t,bottom-floor))
 print('FOOT',name,'minmax',round(min(v for _,v in out),2),round(max(v for _,v in out),2),'samples',[(t,round(v,2)) for t,v in out if t%160==0 or t==1240],flush=True)
