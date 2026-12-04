import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf
import preview_waterfront_full_depth_20261123 as preview

source = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s = Usd.Stage.Open(source, Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):
    s.Load(Sdf.Path(path))
class View: pass
v = View(); v.camera_path = Sdf.Path('/Waterfront_Highlight_Camera')
p = s.GetPrimAtPath(v.camera_path)
c = UsdGeom.Camera(p).GetCamera(0)
c.transform = UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view = c.frustum.ComputeViewMatrix(); v.projection = c.frustum.ComputeProjectionMatrix()
root = s.GetRootLayer(); before = root.ExportToString()
load = preview._load
def failing(name):
    module = load(name)
    if name == 'display_full_view_20261123':
        def fail(stage, plan): raise RuntimeError('injected view failure')
        module.apply = fail
    return module
preview._load = failing
try:
    preview.apply_stage(s, v)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:
    assert 'injected view failure' in str(e), str(e)
assert root.ExportToString() == before and v.camera_path == Sdf.Path('/Waterfront_Highlight_Camera')
print('PASS integrated failure restores exact scene and camera', flush=True)
preview._load = load
preview.apply_stage(s, v)
assert v.camera_path == Sdf.Path('/Waterfront_Full_View_Camera_20261123')
assert s.GetPrimAtPath('/SanFrancisco_City_Backdrop').GetAttribute('userProperties:fartherSkyline20261123c').Get()
assert s.GetPrimAtPath('/World/FREE_Sandy_Rock_Hill').GetAttribute('userProperties:fartherSkyline20261123c').Get()
assert s.GetPrimAtPath('/SeaLevelDisplay_Installed').GetAttribute('userProperties:fullViewDisplayShift20261123').Get()
completed = root.ExportToString()
try:
    preview.apply_stage(s,v)
    raise AssertionError('Expected duplicate guard')
except RuntimeError as e:
    assert 'already applied' in str(e), str(e)
assert root.ExportToString() == completed and v.camera_path == Sdf.Path('/Waterfront_Full_View_Camera_20261123')
print('PASS combined preview and duplicate guard on saved scene', flush=True)
