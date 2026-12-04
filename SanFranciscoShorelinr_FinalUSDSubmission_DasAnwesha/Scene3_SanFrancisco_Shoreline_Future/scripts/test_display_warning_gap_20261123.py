import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_display_warning_gap_20261123 as m
import display_full_view_20261123 as full
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models'): s.Load(Sdf.Path(p))
class View: pass
v=View();v.camera_path=Sdf.Path('/Waterfront_Highlight_Camera')
def refresh():
 p=s.GetPrimAtPath(v.camera_path);c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
 v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
refresh()
root=s.GetRootLayer();original=root.ExportToString()
def run(label):
 before=root.ExportToString();plan=m.preflight(s,v)
 assert plan['factor']>=1.06 and plan['oldgap']+plan['shift']>=4.99
 assert m._relative(s,m.LABEL).GetMax()[1]+plan['shift']<=m._relative(s,m.DISPLAY.AppendChild('DataDivider')).GetMin()[1]-1.
 m.apply(s,plan)
 diffuse,emission=plan['inputs']
 for t in (0,62,124,620,1120,1240):
  col=diffuse.Get(Usd.TimeCode(t));assert col[0]>.2 and col[0]>col[1]*10,(t,col)
 assert diffuse.Get(0)==diffuse.Get(1240)
 assert diffuse.Get(0)[0]>diffuse.Get(62)[0]*2
 assert m._snapshot(s)==plan['snapshot']
 try:m.preflight(s,v);raise AssertionError('Duplicate not rejected')
 except RuntimeError as e: assert 'already applied' in str(e)
 m.rollback(s,plan);assert root.ExportToString()==before
 print('PASS',label,'red from start, pulses, loop, legible gap, preserved values, and rollback',flush=True)
run('saved camera')
before=root.ExportToString();injected=m.preflight(s,v);snapshot=m._snapshot
try:
 m._snapshot=lambda stage: ('injected mismatch',)
 try:m.apply(s,injected);raise AssertionError('Expected injected error')
 except RuntimeError as e:assert 'values or timing' in str(e)
finally:m._snapshot=snapshot
assert root.ExportToString()==before
print('PASS injected mid-apply failure restores entire original layer',flush=True)
plan=full.preflight(s,v);full.apply(s,plan);refresh()
run('full waterfront camera and previously shifted display')
full.rollback(s,plan);assert root.ExportToString()==original
print('PASS both supported display states',flush=True)
