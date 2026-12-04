exec(open('inspect_routes_tmp.py',encoding='utf8').read().split('for x in ref.GetChildren():')[0])
import pedestrian_routes as routes
import math
R=routes.routes(s)
p=s.GetPrimAtPath(routes.PROM+'/Curved_paving_mesh');mesh=UsdGeom.Mesh(p)
pts=mesh.GetPointsAttr().Get(); counts=mesh.GetFaceVertexCountsAttr().Get(); ids=mesh.GetFaceVertexIndicesAttr().Get()
m=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
world=[m.Transform(Gf.Vec3d(q)) for q in pts]
faces=[];i=0
for n in counts: faces.append([world[j] for j in ids[i:i+n]]);i+=n
def inside_triangle(x,z,a,b,c):
 def cross(p,q):return (q[0]-p[0])*(z-p[2])-(q[2]-p[2])*(x-p[0])
 vals=[cross(a,b),cross(b,c),cross(c,a)]
 return min(vals)>=-1e-5 or max(vals)<=1e-5
def on_paving(x,z):
 return any(any(inside_triangle(x,z,face[0],face[k],face[k+1]) for k in range(1,len(face)-1)) for face in faces)
for r in R:
 bad=[]
 for t,(x,y,z) in enumerate(r['positions']):
  if z<1533.7:
   for ox,oz in ((0,0),(-20,0),(20,0),(0,20),(0,-20)):
    px,pz=x+ox,z+oz
    if not on_paving(px,pz) and not (-170<=px<=170 and 1533.7<=pz<=1813.71): bad.append((t,x,z,ox,oz));break
  elif z<=1813.71 and abs(x)>145: bad.append((t,x,z,'ramp-edge'))
  elif z>1813.71 and abs(x)>260:bad.append((t,x,z,'deck-edge'))
 print('MESH_ROUTE',r['name'],'bad',len(bad),'samples',bad[:5])

names=('bench','planter','light','guardrail','post','rail')
obs=[];empty=[]
for p in ref.GetChildren():
 if not any(q in p.GetName().lower() for q in names):continue
 bb=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if bb.IsEmpty():empty.append(p.GetName());continue
 lo,hi=bb.GetMin(),bb.GetMax()
 if hi[1]<152 or lo[1]>330:continue
 obs.append((p.GetName(),lo,hi))
for r in R:
 hits={}
 for t,(x,y,z) in enumerate(r['positions']):
  for name,lo,hi in obs:
   # Only consider props tall enough to meet a walking person; all move with
   # the deck or are fixed in place, so test plan footprint in X/Z.
   if lo[0]-25<=x<=hi[0]+25 and lo[2]-25<=z<=hi[2]+25:
    hits.setdefault(name,[]).append(t)
 print('OBSTACLES',r['name'],'count',len(hits),'details',[(k,min(v),max(v)) for k,v in hits.items()][:30])
print('EMPTY',empty[:30],len(empty))
