import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_upright_rising_overflow_20261123 as combined
import install_barrier_overtopping_20261123 as prior

source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
class View:pass
v=View();p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer()
for existing in (False,True):
    if existing: prior.apply_stage(s,v)
    before=root.ExportToString();load=combined._load
    def failing(name):
        module=load(name)
        if name=='realistic_barrier_overflow_20261123':
            def fail(stage,plan):raise RuntimeError('injected overflow failure')
            module.apply=fail
        return module
    combined._load=failing
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected injected failure')
    except RuntimeError as e:
        assert 'injected overflow failure' in str(e),str(e)
    assert root.ExportToString()==before
    combined._load=load
    combined.apply_stage(s,v)
    base=Sdf.Path('/Guided_Floating_Flood_Barrier_20261123')
    panel=base.AppendChild('FloatingPanel')
    old_fx=panel.AppendChild('IllustrativeOvertopping_20261123')
    new_fx=panel.AppendChild('WaterlineOverflow_20261123')
    assert not s.GetPrimAtPath(old_fx) or not s.GetPrimAtPath(old_fx).IsActive()
    assert s.GetPrimAtPath(base).GetAttribute('userProperties:uprightGuideStop20261123').Get()
    im=UsdGeom.Imageable(s.GetPrimAtPath(new_fx))
    assert im.ComputeVisibility(0)==UsdGeom.Tokens.invisible
    assert im.ComputeVisibility(960)==UsdGeom.Tokens.invisible
    assert im.ComputeVisibility(1120)!=UsdGeom.Tokens.invisible
    hull=UsdGeom.Xformable(s.GetPrimAtPath(panel.AppendChild('Hull')))
    assert tuple(hull.GetOrderedXformOps()[-1].Get())==(60.,180.,300.)
    after=root.ExportToString()
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected duplicate guard')
    except RuntimeError as e:
        assert 'already applied' in str(e),str(e)
    assert root.ExportToString()==after
    assert root.ImportFromString(before) and root.ExportToString()==before
    print('PASS upright wall, no early overflow, later overflow, old effect removed and exact failure rollback; prior:',existing,flush=True)
