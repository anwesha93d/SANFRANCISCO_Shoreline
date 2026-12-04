import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf, Gf
import preview_lower_shore_moored_boat_20261123 as combined
import repair_rocky_shore_20261123 as finish

source = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s = Usd.Stage.Open(source, Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):
    s.Load(Sdf.Path(path))
class View: pass
v = View()
p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer()
for has_finish in (False,True):
    if has_finish: finish.apply(s,finish.preflight(s,v))
    before=root.ExportToString();load=combined._load
    def failing(name):
        m=load(name)
        if name=='install_moored_boat_physx_20261123':
            def fail(stage,plan): raise RuntimeError('injected boat failure')
            m.apply=fail
        return m
    combined._load=failing
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected injected failure')
    except RuntimeError as e:
        assert 'injected boat failure' in str(e),str(e)
    assert root.ExportToString()==before
    combined._load=load
    combined.apply_stage(s,v)
    assert s.GetPrimAtPath('/Distant_Shore_Natural_Finish_20261123')
    assert s.GetPrimAtPath('/SanFrancisco_City_Backdrop').GetAttribute('userProperties:lowerDistantShore20261123').Get()
    p=s.GetPrimAtPath('/Moored_Boat_PhysX_Baked_20261123');assert p
    rope=UsdGeom.BasisCurves(s.GetPrimAtPath('/Moored_Boat_PhysX_Baked_20261123/MooringRope'))
    assert len(rope.GetPointsAttr().GetTimeSamples())==1241
    assert (Gf.Vec3d(rope.GetPointsAttr().Get(0)[0])-Gf.Vec3d(rope.GetPointsAttr().Get(1240)[0])).GetLength()<.01
    after=root.ExportToString()
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected duplicate guard')
    except RuntimeError as e:
        assert 'already' in str(e),str(e)
    assert root.ExportToString()==after
    assert root.ImportFromString(before) and root.ExportToString()==before
    print('PASS combined shoreline and boat, fixed mooring anchor, exact failure rollback, duplicate guard; prior finish:',has_finish,flush=True)
