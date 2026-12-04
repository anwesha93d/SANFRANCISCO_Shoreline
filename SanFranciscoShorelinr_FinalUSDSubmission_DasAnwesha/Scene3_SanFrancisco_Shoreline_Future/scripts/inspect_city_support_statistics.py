import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
from collections import Counter
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
land=s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand');city=s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement/City')
cache=UsdGeom.XformCache(0); lm=cache.GetLocalToWorldTransform(land)
poly=[lm.Transform(Gf.Vec3d(v)) for v in UsdGeom.Mesh(land).GetPointsAttr().Get()[1:]]
def inside(x,z):
    out=False;j=len(poly)-1
    for i,p in enumerate(poly):
        q=poly[j]
        if (p[2]>z)!=(q[2]>z) and x<(q[0]-p[0])*(z-p[2])/(q[2]-p[2])+p[0]: out=not out
        j=i
    return out
low=155.112; hist=Counter(); outside=0;above=0;total=0;xs=[];zs=[];gaps=[]; worst=[]
for p in Usd.PrimRange(city):
    if not p.IsA(UsdGeom.Mesh) or p.GetName().endswith('_window'):continue
    mesh=UsdGeom.Mesh(p); pts=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();inds=mesh.GetFaceVertexIndicesAttr().Get();mat=cache.GetLocalToWorldTransform(p)
    if not pts or not counts:continue
    k=0; bottom=set()
    for n in counts:
        if n==4:
            ids=inds[k:k+4]; ys=[pts[i][2] for i in ids]
            if abs(max(ys)-min(ys))>.01:
                bottom.add(ids[0]); bottom.add(ids[1])
        k+=n
    for i in bottom:
        w=mat.Transform(Gf.Vec3d(pts[i])); gap=w[1]-low; total+=1; above+=(gap>5); hist[round(gap/20)*20]+=1
        if not inside(w[0],w[2]):
            outside+=1;xs.append(w[0]);zs.append(w[2]);gaps.append(gap)
            if len(worst)<12:worst.append((str(p.GetPath()),tuple(round(q,1) for q in w)))
print('bottom vertices',total,'higher than land >5cm',above,'outside land',outside)
print('base gap histogram',hist.most_common(20))
print('outside bounds x',min(xs),max(xs),'z',min(zs),max(zs),'gap minmax',min(gaps),max(gaps))
print('outside samples',worst)
