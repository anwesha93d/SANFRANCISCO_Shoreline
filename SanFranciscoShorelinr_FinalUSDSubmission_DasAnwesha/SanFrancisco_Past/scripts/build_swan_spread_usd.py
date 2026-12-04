import shutil,math
from pxr import Usd,UsdSkel,Gf,Vt
shutil.copyfile('rigged_swan_walk.usdc','rigged_swan_spread.usdc')
s=Usd.Stage.Open('rigged_swan_spread.usdc');f=Usd.Stage.Open('rigged_swan_fly.usdc');s.RemovePrim('/Swan/env_light')
a=next(UsdSkel.Animation(p) for p in s.Traverse() if p.IsA(UsdSkel.Animation));b=next(UsdSkel.Animation(p) for p in f.Traverse() if p.IsA(UsdSkel.Animation));names=a.GetJointsAttr().Get();assert names==b.GetJointsAttr().Get()
rot=a.GetRotationsAttr();base=Vt.QuatfArray(rot.Get(0));wing=[i for i,n in enumerate(names) if '/Wing_Arm_' in str(n)]
for attr in (a.GetRotationsAttr(),a.GetTranslationsAttr(),a.GetScalesAttr()):
 v=attr.Get(0)
 for t in attr.GetTimeSamples():attr.ClearAtTime(t)
 attr.Set(v)
def ease(q):q=max(0,min(1,q));return q*q*(3-2*q)
for t in range(0,401,5):
 amount=ease((t-30)/100)*(1-ease((t-260)/100)); fly=Vt.QuatfArray(b.GetRotationsAttr().Get(3));out=Vt.QuatfArray(base)
 for i in wing:out[i]=Gf.Slerp(amount,base[i],fly[i])
 rot.Set(out,t)
s.SetTimeCodesPerSecond(60);s.SetFramesPerSecond(60);s.SetStartTimeCode(0);s.SetEndTimeCode(400);s.GetRootLayer().Save()
print('wing joints',len(wing))
