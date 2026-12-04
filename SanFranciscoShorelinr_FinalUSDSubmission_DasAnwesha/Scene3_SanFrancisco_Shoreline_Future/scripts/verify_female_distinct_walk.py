import sys,json,math
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel,Gf
root=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
paths=[root+r'\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd',root+r'\female_distinct_walk.usdc']
stages=[Usd.Stage.Open(p) for p in paths]
skels=[next(UsdSkel.Skeleton(p) for p in s.Traverse() if p.IsA(UsdSkel.Skeleton)) for s in stages]
an=next(UsdSkel.Animation(p) for p in stages[1].Traverse() if p.IsA(UsdSkel.Animation))
assert skels[0].GetJointsAttr().Get()==skels[1].GetJointsAttr().Get()==an.GetJointsAttr().Get()
assert an.GetRotationsAttr().GetTimeSamples()==[float(i) for i in range(1,33)]
legacy=Usd.Stage.Open(root+r'\routes_retarget_female_export.usdc')
legacy_skel=next(UsdSkel.Skeleton(p) for p in legacy.Traverse() if p.IsA(UsdSkel.Skeleton))
for name in ('bindTransforms',):
    a=skels[0].GetPrim().GetAttribute(name).Get();b=skels[1].GetPrim().GetAttribute(name).Get()
    delta=max(abs(a[i][r][c]-b[i][r][c]) for i in range(len(a)) for r in range(4) for c in range(4))
    assert delta<.001,(name,delta)
# The animation fully drives all joints. Blender changes some exported rest
# transforms, so compare actual resulting skin transforms on the original rig.
from pxr import Sdf
anim=UsdSkel.Animation.Define(stages[0],'/World/RetargetVerification')
for n in ('joints','translations','rotations','scales'):
    src=an.GetPrim().GetAttribute(n); dst=anim.GetPrim().GetAttribute(n)
    if not dst: dst=anim.GetPrim().CreateAttribute(n,src.GetTypeName())
    if src.Get() is not None:dst.Set(src.Get())
    for t in src.GetTimeSamples():dst.Set(src.Get(t),t)
UsdSkel.BindingAPI.Apply(skels[0].GetPrim()).CreateAnimationSourceRel().SetTargets([anim.GetPath()])
def skel_query(stage,skel):
    p=skel.GetPrim()
    while p and not p.IsA(UsdSkel.Root):p=p.GetParent()
    assert p
    cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(p),Usd.PrimDefaultPredicate)
    return cache.GetSkelQuery(skel)
oq=skel_query(stages[0],skels[0]);eq=skel_query(stages[1],skels[1])
for t in (1,8,16,24,32):
    a=oq.ComputeSkinningTransforms(t);b=eq.ComputeSkinningTransforms(t)
    delta=max(abs(a[i][r][c]-b[i][r][c]) for i in range(len(a)) for r in range(4) for c in range(4))
    assert delta<.05,(t,delta)
q1=an.GetRotationsAttr().Get(1);q32=an.GetRotationsAttr().Get(32)
angles=[]
for a,b in zip(q1,q32):
    dot=abs(a.GetReal()*b.GetReal()+Gf.Dot(a.GetImaginary(),b.GetImaginary()))
    angles.append(2*math.degrees(math.acos(min(1,max(-1,dot)))))
with open(root+r'\people_assets\ground_female_distinct.json') as f:ground=json.load(f)
assert len(ground)==32 and all(math.isfinite(x) for x in ground)
print('PASS 81 joints and skin pose on original character at five frames; 32 time samples; ground range',min(ground),max(ground),'max wrap degrees',max(angles),'wrap ground diff cm',abs(ground[0]-ground[-1]))
