import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_skyline_farther as previous
import connect_distant_shore_20261123 as connector
import soften_distant_shore_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
p=s.GetPrimAtPath('/Waterfront_Highlight_Camera');c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
class View: pass
v=View();v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
for earlier in (False,True):
 if earlier:previous.apply(s,previous.preflight(s,v))
 cp=connector.preflight(s,v);connector.apply(s,cp)
 root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s,v)
 assert len(plan['vertices'])>200
 assert all(plan['vertices'][i][1]<plan['water_y'] for i in range(m.COLS))
 assert all(plan['vertices'][(m.ROWS-1)*m.COLS+i][1]<plan['water_y'] for i in range(m.COLS))
 m.apply(s,plan)
 mesh=UsdGeom.Mesh(s.GetPrimAtPath(m.PATH));points=mesh.GetPointsAttr().Get();st0=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st0')
 assert len(points)==len(st0.Get())==len(plan['vertices'])
 assert mesh.GetFaceVertexCountsAttr().Get() and max(mesh.GetFaceVertexIndicesAttr().Get())<len(points)
 assert plan['helper']._snapshot(s)==plan['snapshot']
 try:m.preflight(s,v);raise AssertionError('duplicate not blocked')
 except RuntimeError as e:assert 'already applied' in str(e)
 m.rollback(s,plan);assert root.ExportToString()==before
 plan=m.preflight(s,v);real=plan['helper']._snapshot
 plan['helper']._snapshot=lambda stage: ('injected mismatch',)
 try:m.apply(s,plan);raise AssertionError('Expected injected error')
 except RuntimeError as e:assert 'animation unexpectedly changed' in str(e)
 assert root.ExportToString()==before
 connector.rollback(s,cp)
 print('PASS softened bank, st0 texture coordinates, clearance, animation and failure rollback; prior background preview:',earlier,flush=True)
