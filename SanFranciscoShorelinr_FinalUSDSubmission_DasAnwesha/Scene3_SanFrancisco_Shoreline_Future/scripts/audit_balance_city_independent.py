import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Usd, UsdGeom, UsdShade
import balance_city_skyline as m

path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage = Usd.Stage.Open(path, Usd.Stage.LoadNone)
stage.Load(m.COAST)
root=stage.GetRootLayer()
before=root.ExportToString()
plan=m.preflight(stage)
paths=[m.CITY,m.GROUND.AppendChild('CityTerrain')]+[m.GROUND.AppendChild('Foundation_%02d'%i) for i in range(5)]
cache=UsdGeom.XformCache(0)
matrices={p:cache.GetLocalToWorldTransform(stage.GetPrimAtPath(p)) for p in paths}
box=m._bbox(stage.GetPrimAtPath(m.CITY))
base=plan['base']; oldheight=box.GetMax()[1]-base
m.apply(stage,plan)
city_colors=[]
for name in ('stone','sandstone','warm_gray','brick','glass_wall','window'):
    p=stage.GetPrimAtPath(m.CITY.AppendPath('City/Mat_'+name+'/Surface'))
    city_colors.append(p.GetAttribute('inputs:diffuseColor').Get())
for i in range(5):
    p=stage.GetPrimAtPath(m.GROUND.AppendPath('Looks/Facade_%02d/Surface'%i))
    c=p.GetAttribute('inputs:diffuseColor').Get()
    assert min(sum(abs(float(c[j])-float(other[j])) for j in range(3)) for other in city_colors)<1e-5
print('PASS: foundation colors still match building materials')
cache=UsdGeom.XformCache(0)
for path,matrix in matrices.items():
    actual=cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))
    for point in [Gf.Vec3d(0,0,0),Gf.Vec3d(100,200,300),Gf.Vec3d(-500,-30,800)]:
        beforepoint=matrix.Transform(point);after=actual.Transform(point)
        assert abs(after[0]-beforepoint[0])<0.002 and abs(after[2]-beforepoint[2])<0.002
        assert abs(after[1]-(base+(beforepoint[1]-base)*m.FACTOR))<0.002
newbox=m._bbox(stage.GetPrimAtPath(m.CITY)); newheight=newbox.GetMax()[1]-base
assert abs(newheight/oldheight-m.FACTOR)<0.0001
assert m._snapshot(stage)==plan['snapshot']
print('PASS: common affine applied to city/terrain/foundation; height ratio',newheight/oldheight)
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS: exact restoration')
