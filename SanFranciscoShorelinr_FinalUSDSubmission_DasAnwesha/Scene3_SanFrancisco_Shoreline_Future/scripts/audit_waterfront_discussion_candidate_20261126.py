import sys,math
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/Waterfront_Pedestrian_Preview','/Waterfront_Discussion_20261126','/SeaLevelDisplay_Installed'):s.Load(path)
crowd=s.GetPrimAtPath('/Waterfront_Discussion_20261126');people=[crowd.GetChild('Observer_Male'),crowd.GetChild('Observer_Female')]
for p,x,z,d in zip(people,(165,235),(2815,2915),(-26,-34)):
 a=p.GetAttribute('xformOp:translate');v=a.Get();a.Set(type(v)(x,v[1],z));rot=p.GetAttribute('xformOp:rotateY')
 for t in rot.GetTimeSamples():rot.Set(rot.Get(t)+d,t)
walkers=s.GetPrimAtPath('/Waterfront_Pedestrian_Preview').GetChildren();nearest=1e9;overlap=[];bench=[];rails=[];pair=[];saved=[]
for t in range(0,1241,20):
 cache=UsdGeom.BBoxCache(t,['default','render','proxy'],useExtentsHint=False);boxes=[cache.ComputeWorldBound(p).ComputeAlignedRange() for p in people];benchbox=cache.ComputeWorldBound(s.GetPrimAtPath('/World/Waterfront_Reference_Models/Bench_back')).ComputeAlignedRange()
 saved.append((boxes,benchbox))
 def overlaps(a,b):return all(a.GetMin()[i]<b.GetMax()[i] and a.GetMax()[i]>b.GetMin()[i] for i in (0,2))
 if overlaps(*boxes):pair.append(t)
 for i,b in enumerate(boxes):
  if overlaps(b,benchbox):bench.append((t,i))
  if b.GetMin()[0]<-289 or b.GetMax()[0]>289 or b.GetMin()[2]<1810 or b.GetMax()[2]>2975:rails.append((t,i,tuple(b.GetMin()),tuple(b.GetMax())))
  p=UsdGeom.XformCache(t).GetLocalToWorldTransform(people[i]).ExtractTranslation()
  for w in walkers:
   q=UsdGeom.XformCache(t).GetLocalToWorldTransform(w).ExtractTranslation();nearest=min(nearest,math.hypot(p[0]-q[0],p[2]-q[2]))
print('CANDIDATE nearest_walkers',nearest,'pair_overlap',pair,'bench_overlap',bench,'rail_overlap',rails[:4],flush=True)
def shifted(b,dx,dz):return (b.GetMin()[0]+dx,b.GetMax()[0]+dx,b.GetMin()[2]+dz,b.GetMax()[2]+dz)
def hit(a,b):return a[0]<b[1]+3 and a[1]>b[0]-3 and a[2]<b[3]+3 and a[3]>b[2]-3
results=[]
for mx in (-10,-5,0,5,10):
 for mz in (-15,-10,-5,0,5,10):
  for fx in (-5,0,5,10):
   for fz in (-15,-10,-5,0,5):
    ok=True
    for boxes,seat in saved:
     a=shifted(boxes[0],mx,mz);b=shifted(boxes[1],fx,fz);seat=shifted(seat,0,0)
     if hit(a,b) or hit(a,seat) or hit(b,seat) or any(v[0]<-285 or v[1]>285 or v[2]<1815 or v[3]>2970 for v in (a,b)):ok=False;break
    if ok:results.append((mx*mx+mz*mz+fx*fx+fz*fz,mx,mz,fx,fz))
print('SEARCH',sorted(results)[:12],flush=True)
