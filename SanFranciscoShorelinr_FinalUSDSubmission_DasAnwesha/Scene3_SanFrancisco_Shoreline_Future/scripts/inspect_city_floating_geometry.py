import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
from collections import Counter
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
coast=s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront')
for p in Usd.PrimRange(coast):
    if p.GetName() in ('CityPlacement','City','CoastalLand','RaisedCoastalBank'):
        print('PRIM',p.GetPath(),p.GetTypeName(), 'vis',UsdGeom.Imageable(p).ComputeVisibility())
        b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
        print('BOUND',tuple(b.GetMin()),tuple(b.GetMax()))
        if p.GetName()=='CoastalLand':
            m=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
            print('POLY', [tuple(round(float(x),2) for x in m.Transform(Gf.Vec3d(v))) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()])
place=s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement/City')
print('CITY LOADED',place.IsLoaded(),'CHILDREN',len(list(place.GetChildren())))
counter=Counter(); cache=UsdGeom.XformCache(0)
for p in Usd.PrimRange(place):
    if not p.IsA(UsdGeom.Mesh) or p.GetName().endswith('_window'): continue
    pts=UsdGeom.Mesh(p).GetPointsAttr().Get()
    if not pts: continue
    m=cache.GetLocalToWorldTransform(p)
    for v in pts[::max(1,len(pts)//3000)]:
        w=m.Transform(Gf.Vec3d(v)); counter[round(w[1]/20)*20]+=1
print('Y hist',counter.most_common(30))
