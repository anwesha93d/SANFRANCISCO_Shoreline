import sys, math, os
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf, Gf
import pedestrian_routes_continuous as routes
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
R=routes.routes(s)
p=s.GetPrimAtPath(routes.PROM+'/Curved_paving_mesh'); mesh=UsdGeom.Mesh(p)
pts=mesh.GetPointsAttr().Get(); counts=mesh.GetFaceVertexCountsAttr().Get(); ids=mesh.GetFaceVertexIndicesAttr().Get()
m=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
world=[m.Transform(Gf.Vec3d(q)) for q in pts]; faces=[];i=0
for n in counts: faces.append([world[j] for j in ids[i:i+n]]);i+=n
def inside_triangle(x,z,a,b,c):
 def cross(p,q): return (q[0]-p[0])*(z-p[2])-(q[2]-p[2])*(x-p[0])
 vals=[cross(a,b),cross(b,c),cross(c,a)]
 return min(vals)>=-1e-5 or max(vals)<=1e-5
def on_paving(x,z):
 return any(any(inside_triangle(x,z,face[0],face[k],face[k+1]) for k in range(1,len(face)-1)) for face in faces)
obs=[];empty=[]
for prim in ref.GetChildren():
 if not any(q in prim.GetName().lower() for q in ('bench','planter','light','guardrail','post','rail')): continue
 bb=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
 if bb.IsEmpty():empty.append(prim.GetName());continue
 lo,hi=bb.GetMin(),bb.GetMax()
 if hi[1]>=152 and lo[1]<=330:obs.append((prim.GetName(),lo,hi))
for route in R:
 bad=[];hits={}
 for t,(x,y,z) in enumerate(route['positions']):
  if z<1533.7:
   for ox,oz in ((0,0),(-20,0),(20,0),(0,20),(0,-20)):
    px,pz=x+ox,z+oz
    if not on_paving(px,pz) and not (-170<=px<=170 and 1533.7<=pz<=1813.71):
     bad.append((t,x,z,ox,oz));break
  elif z<=1813.71 and abs(x)>145: bad.append((t,x,z,'ramp-edge'))
  elif z>1813.71 and abs(x)>260:bad.append((t,x,z,'deck-edge'))
  for name,lo,hi in obs:
   if lo[0]-25<=x<=hi[0]+25 and lo[2]-25<=z<=hi[2]+25:
    hits.setdefault(name,[]).append(t)
 print(route['name'],'bad surface',len(bad),bad[:3],'hits',[(k,min(v),max(v)) for k,v in hits.items()][:20])
 p0,p1=route['positions'][0],route['positions'][-1]
 assert abs(p0[0]-p1[0])<1e-6 and abs(p0[2]-p1[2])<1e-6
print('empty unresolved payloads',empty)
