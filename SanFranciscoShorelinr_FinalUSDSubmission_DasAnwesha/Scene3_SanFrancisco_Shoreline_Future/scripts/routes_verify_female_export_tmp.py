exec(open('routes_compare_skeleton_tmp.py',encoding='utf8').read().split('for f in (a,b):')[0])
a=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd'
b=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\routes_retarget_female_export.usdc'
ss=[Usd.Stage.Open(f) for f in (a,b)]
skels=[next(UsdSkel.Skeleton(p) for p in s.Traverse() if p.IsA(UsdSkel.Skeleton)) for s in ss]
an=next(UsdSkel.Animation(p) for p in ss[1].Traverse() if p.IsA(UsdSkel.Animation))
ja=skels[0].GetJointsAttr().Get();jb=skels[1].GetJointsAttr().Get(); aj=an.GetJointsAttr().Get()
print('ANIMPATH',an.GetPath(),'JOINTS_EQUAL',ja==jb==aj,'COUNT',len(aj))
for field in ('bindTransforms','restTransforms'):
 aa=skels[0].GetPrim().GetAttribute(field).Get();bb=skels[1].GetPrim().GetAttribute(field).Get();print(field,'max',max(max(abs(aa[i][r][c]-bb[i][r][c]) for r in range(4) for c in range(4)) for i in range(len(aa))))
print('TIMES',an.GetRotationsAttr().GetTimeSamples())
