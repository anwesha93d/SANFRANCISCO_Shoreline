import sys
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf
import preview_display_left as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
s.Load('/SeaLevelDisplay_Installed')
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Highlight_Camera'))
if not cam: raise RuntimeError('Saved highlight camera unavailable.')
c=cam.GetCamera(0)
class V:pass
v=V();v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
before=s.GetRootLayer().ExportToString();p=m.preflight(s,v);m.apply(s,p)
assert m._snapshot(s)==p['snapshot']
assert abs(p['attr'].Get()[1]-p['old'][1])<1e-7
assert p['delta'].GetLength()>0
m.rollback(s,p)
assert s.GetRootLayer().ExportToString()==before
print('PASS: saved camera safe leftward movement, display animation preserved, exact restoration')
