import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf
import repair_rocky_shore_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
before=s.GetRootLayer().ExportToString();plan=m.preflight(s)
assert len(plan['points'])==307 and len(plan['centers'])==30
assert len(plan['cityverts'])>100 and len(plan['cityfaces'])>100
assert min(v[1] for v in plan['cityverts'])<plan['water_y']
assert max(v[1] for v in plan['cityverts'])>plan['water_y']
for k in range(m.COLS):
 assert plan['points'][k][1]<plan['water_y']
 assert plan['points'][(m.ROWS-1)*m.COLS+k][1]<plan['water_y']
m.apply(s,plan)
assert m._helper()._snapshot(s)==plan['snapshot']
for i in range(3):
 p=s.GetPrimAtPath(m.NEW.AppendChild('RockOutcrops_%d'%i));mesh=UsdGeom.Mesh(p)
 assert len(mesh.GetPointsAttr().Get())==180 and len(mesh.GetFaceVertexCountsAttr().Get())==320
 assert UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
assert UsdShade.MaterialBindingAPI(s.GetPrimAtPath(m.SHORE)).ComputeBoundMaterial()[0].GetPath()==m.NEW.AppendPath('Looks/Bank')
city=UsdGeom.Mesh(s.GetPrimAtPath(m.NEW.AppendChild('CityShoreBank')))
assert len(city.GetPointsAttr().Get())==len(plan['cityverts'])
assert max(city.GetFaceVertexIndicesAttr().Get())<len(plan['cityverts'])
assert UsdShade.MaterialBindingAPI(city.GetPrim()).ComputeBoundMaterial()[0].GetPath()==m.NEW.AppendPath('Looks/CityBank')
try:m.preflight(s);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already' in str(e)
m.rollback(s,plan);assert s.GetRootLayer().ExportToString()==before
plan=m.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,plan);raise AssertionError('Expected failure')
except RuntimeError as e:assert 'unexpectedly changed' in str(e)
assert s.GetRootLayer().ExportToString()==before
print('PASS rough shoreline, low outcrops, animation preservation, clearance and exact rollback',flush=True)
