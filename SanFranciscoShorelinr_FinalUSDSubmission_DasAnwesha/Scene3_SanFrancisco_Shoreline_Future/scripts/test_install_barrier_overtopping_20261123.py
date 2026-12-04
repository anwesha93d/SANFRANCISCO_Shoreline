import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import install_barrier_overtopping_20261123 as combined
import install_guided_flood_barrier_20261123 as barrier
import preview_lower_shore_moored_boat_20261123 as old

source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
class View:pass
v=View();p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer()
for existing in (False,True):
    if existing:
        old.apply_stage(s,v)
        barrier.apply(s,barrier.preflight(s,v))
    before=root.ExportToString();load=combined._load
    def failing(name):
        module=load(name)
        if name=='preview_barrier_overtopping_20261123':
            def fail(stage,plan):raise RuntimeError('injected overtopping failure')
            module.apply=fail
        return module
    combined._load=failing
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected injected failure')
    except RuntimeError as e:
        assert 'injected overtopping failure' in str(e),str(e)
    assert root.ExportToString()==before
    combined._load=load
    combined.apply_stage(s,v)
    assert s.GetPrimAtPath(barrier.BARRIER) and not s.GetPrimAtPath(barrier.BOAT)
    effect=s.GetPrimAtPath('/Guided_Floating_Flood_Barrier_20261123/FloatingPanel/IllustrativeOvertopping_20261123')
    assert effect
    panel=UsdGeom.Xformable(s.GetPrimAtPath(barrier.BARRIER.AppendChild('FloatingPanel'))).GetOrderedXformOps()[0].GetAttr()
    assert len(panel.GetTimeSamples())==1241
    opacity=s.GetPrimAtPath(effect.GetPath().AppendPath('Looks/Foam/Surface')).GetAttribute('inputs:opacity')
    assert opacity.Get(0)==0 and opacity.Get(180)>.5 and opacity.Get(1240)==0
    after=root.ExportToString()
    try:
        combined.apply_stage(s,v)
        raise AssertionError('Expected duplicate guard')
    except RuntimeError as e:
        assert 'already present' in str(e),str(e)
    assert root.ExportToString()==after
    assert root.ImportFromString(before) and root.ExportToString()==before
    print('PASS overtopping with/without prior barrier, early visible crest, preserved boat removal and exact rollback; existing:',existing,flush=True)
