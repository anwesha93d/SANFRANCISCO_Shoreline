exec(open('temp_uniform_compat.py').read().split('for sex,dir')[0])
for sex,dir in [('male','Uniform_M_0001'),('female','Uniform_F_0001')]:
 src=Usd.Stage.Open(str(base/dir/(dir.lower()+'.usd'))); out=Usd.Stage.Open(str(m.FOLDER/'people_assets'/('uniform_'+sex+'_walk.usdc')))
 ss=next(UsdSkel.Skeleton(p) for p in src.Traverse() if p.IsA(UsdSkel.Skeleton));es=next(UsdSkel.Skeleton(p) for p in out.Traverse() if p.IsA(UsdSkel.Skeleton));a=next(UsdSkel.Animation(p) for p in out.Traverse() if p.IsA(UsdSkel.Animation))
 print(sex,'skeletons',len(ss.GetJointsAttr().Get()),len(es.GetJointsAttr().Get()),'jointmatch',ss.GetJointsAttr().Get()==es.GetJointsAttr().Get()==a.GetJointsAttr().Get(),'frames',a.GetRotationsAttr().GetTimeSamples()[:3],a.GetRotationsAttr().GetTimeSamples()[-1])
 am=ss.GetBindTransformsAttr().Get();bm=es.GetBindTransformsAttr().Get();print('binddiff',max(abs(am[i][r][c]-bm[i][r][c]) for i in range(len(am)) for r in range(4) for c in range(4)))
