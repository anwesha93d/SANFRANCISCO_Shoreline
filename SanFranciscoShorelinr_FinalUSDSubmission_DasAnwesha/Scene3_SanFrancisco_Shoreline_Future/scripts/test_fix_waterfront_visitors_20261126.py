import sys,os,importlib.util
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
spec=importlib.util.spec_from_file_location('vis','fix_waterfront_visitors_20261126.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/Waterfront_Discussion_20261126','/Separate_Scientist_Podium_20261126'):s.Load(p)
asset=os.path.abspath('people_assets/visitors_converted')
for f in ('andre.usdc','mei.usdc'):
 a=Usd.Stage.Open(os.path.join(asset,f))
 for p in a.Traverse():
  for x in p.GetAttributes():
   if x.GetTypeName()==Sdf.ValueTypeNames.Asset and x.Get():
    name=x.Get().path
    if name and not os.path.isfile(os.path.join(asset,name)):raise AssertionError('Missing texture: '+name)
v.apply(s,asset)
for sex in ('Male','Female'):
 p=s.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+sex)
 assert UsdGeom.Imageable(s.GetPrimAtPath(p.GetPath().AppendChild('Character'))).ComputeVisibility()==UsdGeom.Tokens.invisible
 model=s.GetPrimAtPath(p.GetPath().AppendPath('DistinctVisitor/Model'))
 anim=next(p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Animation));attr=anim.GetAttribute('rotations')
 assert attr.Get(Usd.TimeCode(0)) != attr.Get(Usd.TimeCode(300)), 'static character'
 root=next(p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Root));skel=next(p for p in Usd.PrimRange(root) if p.IsA(UsdSkel.Skeleton))
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel))
 meshes=[p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Mesh)]
 samples=[]
 for t in (0,300,620,1240):
  allpts=[];xf=UsdGeom.XformCache(t)
  for mesh in meshes:
   g=UsdGeom.Mesh(mesh);orig=g.GetPointsAttr().Get();pts=type(orig)(orig);q=cache.GetSkinningQuery(mesh);assert q.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(t),pts,t)
   mat=xf.GetLocalToWorldTransform(mesh);allpts.extend(mat.Transform(x) for x in pts)
  lo=min(x[1] for x in allpts);hi=max(x[1] for x in allpts);floor=v.deck_top(s.GetPrimAtPath(v.DECK),t)
  assert -0.4<=lo-floor<=0.5,(sex,t,lo-floor)
  assert 145<hi-lo<210,(sex,t,hi-lo)
  samples.append((round(lo-floor,2),round(hi-lo,1)))
 print('BODY',sex,samples,flush=True)
 print('CHECK',sex,'animated and old model hidden',flush=True)
print('PASS: both animated characters grounded, texture paths resolve; root layer was not saved',flush=True)
