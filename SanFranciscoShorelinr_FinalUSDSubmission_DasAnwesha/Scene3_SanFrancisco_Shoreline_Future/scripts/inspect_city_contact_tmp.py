import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
paths=['/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/ColoredWaterfront','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/SanFrancisco_City_Backdrop/ColoredWaterfront/RaisedCoastalBank','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement','/World/Water']
for path in paths:
 p=stage.GetPrimAtPath(path); b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 print(path,'range',b.GetMin(),b.GetMax(),'vis',UsdGeom.Imageable(p).ComputeVisibility())
 if p.IsA(UsdGeom.Mesh):
  m=UsdGeom.XformCache(0).GetLocalToWorldTransform(p);pts=UsdGeom.Mesh(p).GetPointsAttr().Get();print('points',len(pts),'world',list(m.Transform(Gf.Vec3d(v)) for v in pts[:20]))
city=stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement/City')
tile=[]
for p in Usd.PrimRange(city):
 if p.IsA(UsdGeom.Mesh) and not p.GetName().endswith('_window'):
  b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange();tile.append((round(b.GetMin()[0],1),round(b.GetMax()[0],1),round(b.GetMin()[1],1),round(b.GetMin()[2],1),round(b.GetMax()[2],1),p.GetName()))
print('tiles',len(tile))
print('spatial extreme',sorted(tile,key=lambda t:t[3])[:15])
print('highest base',sorted(tile,key=lambda t:t[2],reverse=True)[:15])
