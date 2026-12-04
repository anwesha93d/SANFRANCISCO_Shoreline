import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_waterfront_full_depth_20261123 as earlier
import preview_display_and_shore_join_20261123 as recent
import preview_display_clear_blink_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
class View: pass
v=View();v.camera_path=Sdf.Path('/Waterfront_Highlight_Camera')
def refresh():
 p=s.GetPrimAtPath(v.camera_path);c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
 v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
refresh();earlier.apply_stage(s,v);refresh();recent.apply_stage(s,v)
root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s,v)
oldscale=plan['oldscale'];oldbars={n:v for n,_,v in plan['bars']}
m.apply(s,plan)
assert abs(plan['scale'].Get()[0]/oldscale[0]-1.06)<1e-5
for name,attr,old in plan['bars']:
 i=1 if name=='Upper' else 0
 assert abs(attr.Get()[i]/old[i]-1.75)<1e-5
opacity=plan['shader'].GetInput('opacity').GetAttr()
for t,want in ((0,1),(26,1),(31,.06),(88,.06),(93,1),(124,1),(1240,1)):
 assert abs(opacity.Get(Usd.TimeCode(t))-want)<1e-5,(t,opacity.Get(Usd.TimeCode(t)))
assert m._snapshot(s)==plan['snapshot']
try:m.preflight(s,v);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already applied' in str(e)
m.rollback(s,plan);assert root.ExportToString()==before
plan=m.preflight(s,v);orig=m._snapshot
try:
 m._snapshot=lambda stage: ('injected mismatch',)
 try:m.apply(s,plan);raise AssertionError('Expected failure')
 except RuntimeError as e:assert 'changed unexpectedly' in str(e)
finally:m._snapshot=orig
assert root.ExportToString()==before
print('PASS 6 percent enlargement, 75 percent thicker border, bright/dim opacity timing and loop, values and animation preserved, duplicate guard and failure rollback on both unsaved previews',flush=True)
