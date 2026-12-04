import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
import install_guided_flood_barrier_20261123 as m
import preview_lower_shore_moored_boat_20261123 as prior
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
class View: pass
v=View();p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p);v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer()
for has_boat in (False,True):
 if has_boat:prior.apply_stage(s,v)
 before=root.ExportToString();plan=m.preflight(s,v)
 assert plan['boat']==has_boat
 assert s.GetPrimAtPath(m.BOAT).IsActive()==has_boat if has_boat else not s.GetPrimAtPath(m.BOAT)
 m.apply(s,plan)
 assert not s.GetPrimAtPath(m.BOAT) or not s.GetPrimAtPath(m.BOAT).IsActive()
 panel=UsdGeom.Xformable(s.GetPrimAtPath(m.BARRIER.AppendChild('FloatingPanel'))).GetOrderedXformOps()[0].GetAttr()
 assert len(panel.GetTimeSamples())==1241
 for f in (0,310,620,930,1120,1240):
  value=panel.Get(f);assert abs(value[1]-(plan['water_y']+plan['samples'][f]))<.001
  assert value[1]-45>=plan['water_y']-170 and value[1]+45<=plan['water_y']+270
 assert abs(panel.Get(1240)[1]-panel.Get(0)[1]-134.112)<15
 assert m._helper()._snapshot(s)==plan['snapshot']
 after=root.ExportToString()
 try:m.preflight(s,v);raise AssertionError('Duplicate barrier not blocked')
 except RuntimeError as e:assert 'already installed' in str(e)
 m.rollback(s,plan);assert root.ExportToString()==before
 plan=m.preflight(s,v);plan['helper']._snapshot=lambda stage:('injected mismatch',)
 try:m.apply(s,plan);raise AssertionError('Expected injected failure')
 except RuntimeError as e:assert 'changed unexpectedly' in str(e)
 assert root.ExportToString()==before
 print('PASS boat removal, rail clearance, all 1241 samples, animation, duplicate guard, exact failure rollback; prior boat:',has_boat,flush=True)
