"""Ensure a distant promenade-mounted fixture doesn't cause a false collision."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Sdf,Usd,UsdGeom
import research_scientists_deck_safe_surface_20261124 as m

s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected'):
 s.Load(Sdf.Path(p))
parent=Sdf.Path('/World/Waterfront_Reference_Models/FIXED_curved_promenade')
world=UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(parent))
anchor=UsdGeom.Xform.Define(s,parent.AppendChild('RemoteFixtureRegression'))
anchor.AddTransformOp().Set(Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(-1000,200,1620))*world.GetInverse())
f=UsdGeom.Cube.Define(s,anchor.GetPath().AppendChild('Light'));f.CreateSizeAttr(1.)
f.AddScaleOp().Set(Gf.Vec3f(20,160,20))
b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(f.GetPrim()).ComputeAlignedRange()
assert b.GetMax()[0]<0 and b.GetMax()[2]>1590,(b.GetMin(),b.GetMax())
plan=m.preflight(s)
assert plan
print('PASS remote promenade fixture did not produce false research-deck collision',flush=True)
actual=UsdGeom.Xform.Define(s,parent.AppendChild('ActualCollisionRegression'))
actual.AddTransformOp().Set(Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(850,200,1820))*world.GetInverse())
collider=UsdGeom.Cube.Define(s,actual.GetPath().AppendChild('Light'));collider.CreateSizeAttr(1.)
collider.AddScaleOp().Set(Gf.Vec3f(40,100,40))
before=s.GetRootLayer().ExportToString()
try:
 m.preflight(s)
 raise AssertionError('A fixture actually inside the research deck was not rejected')
except RuntimeError as e:
 assert 'overlap' in str(e),str(e)
assert s.GetRootLayer().ExportToString()==before
print('PASS genuine overlapping fixture is rejected without scene mutation',flush=True)
