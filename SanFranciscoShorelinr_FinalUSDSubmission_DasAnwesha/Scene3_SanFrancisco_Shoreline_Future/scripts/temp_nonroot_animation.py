exec(open('test_speed_up_waterfront_guarded.py').read().split("r=s.GetRootLayer()")[0])
from collections import Counter
c=Counter(); examples=[]
for prim in s.Traverse():
 if prim.GetPath().HasPrefix(Sdf.Path('/SeaLevelDisplay_Installed')): continue
 for a in prim.GetAttributes():
  if not a.GetTimeSamples(): continue
  st=a.GetPropertyStack()
  if not st or st[0].layer != s.GetRootLayer():
   c[str(prim.GetPath()).split('/')[1]]+=1
   if len(examples)<30: examples.append(str(a.GetPath()))
print('SOURCE_ANIMATION',c);print('\n'.join(examples))
