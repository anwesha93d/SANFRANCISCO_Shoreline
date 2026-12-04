import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
import research_scientists_deck_safe_surface_20261124 as m

source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):
    s.Load(Sdf.Path(path))
root=s.GetRootLayer()
base_surface=m._bounds(s,m.SURFACE,0).GetMax()[1]
lamp=UsdGeom.Cube.Define(s,m.DECK.AppendChild('QA_SyntheticTallLamp'))
lamp.CreateSizeAttr(1);lamp.AddTranslateOp().Set(Gf.Vec3d(0,320,0));lamp.AddScaleOp().Set(Gf.Vec3f(20,200,20))
assert m._bounds(s,m.DECK,0).GetMax()[1]>base_surface+150
# An unrelated fixture at the far end of the promenade expands the aggregate
# promenade box into the research site; individual bounds remain separate.
prom=Sdf.Path('/World/Waterfront_Reference_Models/FIXED_curved_promenade')
parent=UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(prom))
def fixture(name,position):
    c=UsdGeom.Cube.Define(s,prom.AppendChild(name));c.CreateSizeAttr(1)
    world=Gf.Matrix4d(1);world.SetScale(Gf.Vec3d(20,100,20));world.SetTranslateOnly(Gf.Vec3d(*position))
    c.AddTransformOp().Set(world*parent.GetInverse())
    return c
far=fixture('QA_FarFixture',(-1000,230,1620))
aggregate=m._bounds(s,prom,0)
assert aggregate.GetMax()[2]>1570 and aggregate.GetMax()[0]>600
before=root.ExportToString();p=m.preflight(s)
assert abs(p['heights'][0]-base_surface)<.01
m.apply(s,p)
move=UsdGeom.Xformable(s.GetPrimAtPath(m.GROUP)).GetOrderedXformOps()[0].GetAttr()
for frame in (0,310,620,930,1120,1240):
    assert abs(move.Get(frame)[1]-m._bounds(s,m.SURFACE,frame).GetMax()[1])<.05
assert p['helper']._snapshot(s)==p['snapshot']
m.rollback(s,p);assert root.ExportToString()==before
# A separate actual overlap must still abort instead of being ignored.
near=fixture('QA_NearFixture',(850,230,1820))
try:
    m.preflight(s)
    raise AssertionError('Expected true obstacle collision to be rejected')
except RuntimeError as e:
    assert 'could overlap' in str(e),str(e)
assert s.RemovePrim(near.GetPath())
attr=s.GetPrimAtPath(m.DECK).GetAttribute('xformOp:translate')
default=attr.Get();times=attr.GetTimeSamples();values=[attr.Get(t) for t in times]
parent_world=UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(m.DECK).GetParent())
delta=parent_world.GetInverse().TransformDir(Gf.Vec3d(0,50,0))
def shifted(v):return type(v)(*(v[i]+delta[i] for i in range(3)))
if default is not None:attr.Set(shifted(default))
for t,val in zip(times,values):attr.Set(shifted(val),t)
shifted_surface=m._bounds(s,m.SURFACE,0).GetMax()[1]
assert abs(shifted_surface-base_surface-50.)<.05
p=m.preflight(s);assert abs(p['heights'][0]-shifted_surface)<.01
m.apply(s,p)
move=UsdGeom.Xformable(s.GetPrimAtPath(m.GROUP)).GetOrderedXformOps()[0].GetAttr()
assert abs(move.Get(0)[1]-shifted_surface)<.05
print('PASS tall attached geometry ignored; raised deck tracked at surface; timeline and rollback preserved',flush=True)
