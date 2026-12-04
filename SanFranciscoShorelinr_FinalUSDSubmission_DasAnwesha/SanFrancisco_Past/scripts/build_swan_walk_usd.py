import shutil
from pxr import Usd,UsdSkel
shutil.copyfile('rigged_swan_walk.usdc','rigged_swan_walk_loop.usdc')
src=Usd.Stage.Open('rigged_swan_walk.usdc');s=Usd.Stage.Open('rigged_swan_walk_loop.usdc');s.RemovePrim('/Swan/env_light')
a=next(UsdSkel.Animation(p) for p in s.Traverse() if p.IsA(UsdSkel.Animation));b=next(UsdSkel.Animation(p) for p in src.Traverse() if p.IsA(UsdSkel.Animation))
for get in ('GetRotationsAttr','GetTranslationsAttr','GetScalesAttr'):
 out=getattr(a,get)();source=getattr(b,get)();sample=[(t,source.Get((t*24./60.)%24.)) for t in range(0,401,4)]
 for t in out.GetTimeSamples():out.ClearAtTime(t)
 for t,v in sample:out.Set(v,t)
s.SetTimeCodesPerSecond(60);s.SetFramesPerSecond(60);s.SetStartTimeCode(0);s.SetEndTimeCode(400);s.GetRootLayer().Save();print('completed')
