import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import display_full_view_20261123 as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models');s.Load('/SeaLevelDisplay_Installed')
class View: pass
v=View();v.camera_path=Sdf.Path('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(s.GetPrimAtPath(v.camera_path)).GetCamera(0)
v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
before=s.GetRootLayer().ExportToString()
p=m.preflight(s,v)
print('lens factor',p['zoom'],'display before',p['baseline'][0],'after',p['display_rects'][0])
print('waterfront bounds across timeline',p['waterfront_rects'])
assert all(m._inside(r) for r in p['waterfront_rects']+p['display_rects'])
assert all(sum(n[:2]) < sum(o[:2])-.2 for o,n in zip(p['baseline'],p['display_rects']))
m.apply(s,p)
assert v.camera_path==m.CAMERA and m._waterfront_motion(s)==p['motion']
assert abs(p['attr'].Get()[1]-p['old'][1])<1e-7
new=UsdGeom.Camera(s.GetPrimAtPath(m.CAMERA)).GetCamera(0)
assert max(abs(new.frustum.ComputeViewMatrix()[i][j]-p['world'].GetInverse()[i][j]) for i in range(4) for j in range(4))<1e-7
m.rollback(s,p)
assert v.camera_path==Sdf.Path('/Waterfront_Highlight_Camera') and s.GetRootLayer().ExportToString()==before
print('PASS full waterfront/display fit at six frames, left shift, camera, animation and exact rollback')
