import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf
import preview_clear_warning_soft_shore_20261123 as combined
import preview_waterfront_full_depth_20261123 as earlier
import preview_display_and_shore_join_20261123 as recent

source = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s = Usd.Stage.Open(source, Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):
    s.Load(Sdf.Path(path))
class View: pass
v = View(); v.camera_path = Sdf.Path('/Waterfront_Highlight_Camera')
def refresh():
    p = s.GetPrimAtPath(v.camera_path); c = UsdGeom.Camera(p).GetCamera(0)
    c.transform = UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
    v.view = c.frustum.ComputeViewMatrix(); v.projection = c.frustum.ComputeProjectionMatrix()
refresh(); earlier.apply_stage(s,v); refresh(); recent.apply_stage(s,v)
root=s.GetRootLayer(); before=root.ExportToString(); load=combined._load
def failing(name):
    m=load(name)
    if name=='soften_distant_shore_20261123':
        def fail(stage, plan): raise RuntimeError('injected shoreline failure')
        m.apply=fail
    return m
combined._load=failing
try:
    combined.apply_stage(s,v)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:
    assert 'injected shoreline failure' in str(e),str(e)
assert root.ExportToString()==before
combined._load=load
combined.apply_stage(s,v)
assert s.GetPrimAtPath('/SeaLevelDisplay_Installed').GetAttribute('userProperties:clearWarningBlink20261123').Get()
mesh=UsdGeom.Mesh(s.GetPrimAtPath('/Distant_Shore_Rock_Transition_20261123'))
assert mesh.GetPrim().GetAttribute('userProperties:organicShore20261123').Get()
assert len(UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st0').Get())==len(mesh.GetPointsAttr().Get())
shader=s.GetPrimAtPath('/SeaLevelDisplay_Installed/RiseProgressSignal/SignalMaterial/Surface')
opacity=shader.GetAttribute('inputs:opacity')
assert abs(opacity.Get(0)-1.)<1e-5 and abs(opacity.Get(31)-.06)<1e-5 and abs(opacity.Get(1240)-1.)<1e-5
after=root.ExportToString()
try:
    combined.apply_stage(s,v)
    raise AssertionError('Expected duplicate guard')
except RuntimeError as e:
    assert 'already applied' in str(e),str(e)
assert root.ExportToString()==after
print('PASS integrated preview, bright/dim loop, texture mapping, exact failure rollback and duplicate guard',flush=True)
