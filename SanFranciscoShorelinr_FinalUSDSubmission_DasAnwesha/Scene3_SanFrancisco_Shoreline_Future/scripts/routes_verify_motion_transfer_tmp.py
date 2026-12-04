exec(open('routes_compare_skeleton_tmp.py',encoding='utf8').read().split('for f in (a,b):')[0])
from pxr import Sdf
if '--female' in sys.argv:
 a=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd'
 b=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_female_export.usdc'
orig=Usd.Stage.Open(a); exp=Usd.Stage.Open(b)
oskel=next(UsdSkel.Skeleton(p) for p in orig.Traverse() if p.IsA(UsdSkel.Skeleton))
eskel=next(UsdSkel.Skeleton(p) for p in exp.Traverse() if p.IsA(UsdSkel.Skeleton))
eanim=next(UsdSkel.Animation(p) for p in exp.Traverse() if p.IsA(UsdSkel.Animation))
anim=UsdSkel.Animation.Define(orig,'/World/RetargetVerification')
for n in ('joints','translations','rotations','scales'):
 src=eanim.GetPrim().GetAttribute(n); dst=anim.GetPrim().GetAttribute(n)
 if not dst: dst=anim.GetPrim().CreateAttribute(n,src.GetTypeName())
 v=src.Get()
 if v is not None: dst.Set(v)
 for t in src.GetTimeSamples():dst.Set(src.Get(t),t)
UsdSkel.BindingAPI.Apply(oskel.GetPrim()).CreateAnimationSourceRel().SetTargets([anim.GetPath()])
def cache_for(stage,skel):
 p=skel.GetPrim()
 while p and not p.IsA(UsdSkel.Root):p=p.GetParent()
 print('ROOT',p.GetPath() if p else None)
 if not p: raise RuntimeError('Missing skelroot')
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(p),Usd.PrimDefaultPredicate)
 query=cache.GetSkelQuery(skel); print('SKELQUERY',query,'ANIMQUERY',query.GetAnimQuery());return query
oq=cache_for(orig,oskel);eq=cache_for(exp,eskel)
for t in (1,8,16,24,32):
 av=oq.ComputeSkinningTransforms(t);bv=eq.ComputeSkinningTransforms(t)
 print('TIME',t,'JOINTS',len(av),len(bv),'MAXMATDIFF',max(abs(av[i][r][c]-bv[i][r][c]) for i in range(len(av)) for r in range(4) for c in range(4)))
