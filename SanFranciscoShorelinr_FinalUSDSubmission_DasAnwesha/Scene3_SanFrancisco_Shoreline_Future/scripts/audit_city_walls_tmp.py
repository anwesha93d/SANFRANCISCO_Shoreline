import sys, collections,math
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf,UsdShade
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
city=stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement/City')
c=collections.Counter(); xs=[]; hs=[]
for p in Usd.PrimRange(city):
 if not p.IsA(UsdGeom.Mesh) or p.GetName().endswith('_window'): continue
 mesh=UsdGeom.Mesh(p);pts=mesh.GetPointsAttr().Get(); counts=mesh.GetFaceVertexCountsAttr().Get(); ids=mesh.GetFaceVertexIndicesAttr().Get();mat=UsdGeom.XformCache(0).GetLocalToWorldTransform(p); start=0
 for n in counts:
  ix=ids[start:start+n];start+=n
  if n!=4:continue
  v=[pts[j] for j in ix]
  if abs(v[0][2]-v[1][2])>.0001 or abs(v[2][2]-v[3][2])>.0001 or v[2][2]-v[0][2]<.01:continue
  lo=mat.Transform(Gf.Vec3d(v[0]));hs.append(lo[1]);xs.append((lo[0],lo[2]));c[p.GetName().split('_')[-1]]+=1
print('wall counts',c,'total',sum(c.values()))
hs.sort();print('bottom height min/median/max',hs[0],hs[len(hs)//2],hs[-1]);print('above base >5/50/100/500cm',[sum(h>155.112+k for h in hs) for k in (5,50,100,500)])
