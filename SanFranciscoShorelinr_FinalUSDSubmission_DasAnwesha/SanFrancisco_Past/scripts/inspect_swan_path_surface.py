from pxr import Usd,UsdGeom
import past_cinematic_sun_swans_fog as h
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\SanFrancisco_Past.usd');world=s.GetPrimAtPath('/World');c=UsdGeom.BBoxCache(0,['default','render','proxy']);ls=[]
for p in world.GetChildren():
 if p.GetName().startswith('Gardening__Park__Landscape'):
  b=c.ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty():ls.append((p,b,h.surface_sampler(s,p,0)))
def sample(x,z):
 vals=[]
 for p,b,fn in ls:
  lo,hi=b.GetMin(),b.GetMax()
  if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
   v=fn(x,z)
   if v is not None:vals.append(v)
 return max(vals) if vals else None
p,b,fn=max(ls,key=lambda v:v[1].GetSize()[0]*v[1].GetSize()[2]);lo,hi=b.GetMin(),b.GetMax();options=[]
for i in range(1,8):
 for j in range(1,8):
  x=lo[0]+b.GetSize()[0]*i/8;z=lo[2]+b.GetSize()[2]*j/8;vs=[sample(x+d,z) for d in (-60,-40,-20,0,20,40,60)]
  if all(v is not None and v>-70 for v in vs):options.append((round(max(vs)-min(vs),2),round(x),round(z),[round(v) for v in vs]))
print('BEST',sorted(options)[:8])
