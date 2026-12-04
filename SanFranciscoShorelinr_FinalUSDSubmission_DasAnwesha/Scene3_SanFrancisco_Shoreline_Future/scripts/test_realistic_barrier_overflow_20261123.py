import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf
import install_guided_flood_barrier_20261123 as b
import preview_upright_guided_barrier_20261123 as u
import realistic_barrier_overflow_20261123 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
b.apply(s,b.preflight(s));u.apply(s,u.preflight(s));root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s)
print('FIRST CROSSING',plan['crossings'][0],'excess at last',plan['relative'][-1]-plan['crest'],flush=True)
assert 900 < plan['crossings'][0] < 1100
assert plan['relative'][0]<plan['crest'] and plan['relative'][-1]>plan['crest']+20
assert plan['forms'][0][-2]==0 and plan['forms'][-1][-2]>.9
m.apply(s,plan)
fx=s.GetPrimAtPath(m.FX);assert fx
vis=UsdGeom.Imageable(fx).GetVisibilityAttr()
assert vis.Get(0)==UsdGeom.Tokens.invisible
assert vis.Get(plan['crossings'][0]-1)==UsdGeom.Tokens.invisible
assert vis.Get(plan['crossings'][0])==UsdGeom.Tokens.inherited
assert vis.Get(1240)==UsdGeom.Tokens.inherited
for name,count in (('SurfaceFlow',31*8),('DownstreamSheet',31*7)):
 p=s.GetPrimAtPath(m.FX.AppendChild(name));mesh=UsdGeom.Mesh(p)
 assert len(mesh.GetPointsAttr().Get(1240))==count
 assert UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPath()==plan['water_material'].GetPath()
 assert len(UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st').Get())==count
assert plan['helper']._snapshot(s)==plan['snapshot']
try:m.preflight(s);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already present' in str(e)
m.rollback(s,plan);assert root.ExportToString()==before
plan=m.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,plan);raise AssertionError('Expected injected failure')
except RuntimeError as e:assert 'changed unexpectedly' in str(e),str(e)
assert root.ExportToString()==before
print('PASS physically gated overtopping, ocean material/UV, unchanged animation, exact rollback',flush=True)
