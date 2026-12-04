exec(open('temp_uniform_compat.py').read().split('for sex,dir')[0])
for sex in ('male','female'):
 stage,anim,joints,ground=m._clip(sex)
 orig=Usd.Stage.Open(str(m.ASSETS[sex])); sk=next(UsdSkel.Skeleton(p) for p in orig.Traverse() if p.IsA(UsdSkel.Skeleton)); r=sk.GetRestTransformsAttr().Get();j=sk.GetJointsAttr().Get(); k=list(j).index('RL_BoneRoot/Hip')
 print(sex,'hip rest',UsdSkel.DecomposeTransform(r[k])[0], 'clip frames hip translations',[(t,anim.GetTranslationsAttr().Get(t)[k]) for t in (1,8,16,24,32)])
 print('frames',anim.GetTranslationsAttr().GetTimeSamples()[:35])
