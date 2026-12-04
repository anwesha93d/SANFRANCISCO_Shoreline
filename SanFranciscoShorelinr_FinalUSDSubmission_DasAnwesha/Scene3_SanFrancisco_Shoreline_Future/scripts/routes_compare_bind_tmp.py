exec(open('routes_compare_skeleton_tmp.py',encoding='utf8').read().split('for f in (a,b):')[0])
ss=[Usd.Stage.Open(f) for f in (a,b)]
skels=[next(UsdSkel.Skeleton(p) for p in s.Traverse() if p.IsA(UsdSkel.Skeleton)) for s in ss]
for field in ('restTransforms','bindTransforms'):
 aa=skels[0].GetPrim().GetAttribute(field).Get();bb=skels[1].GetPrim().GetAttribute(field).Get()
 diffs=[max(abs(aa[i][r][c]-bb[i][r][c]) for r in range(4) for c in range(4)) for i in range(len(aa))]
 print(field,'max',max(diffs),'first 15',diffs[:15])
