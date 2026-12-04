import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf
import preview_fog_research_watermeter_20261124 as combined

source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
class View:pass
v=View();p=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123') or s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer();before=root.ExportToString();load=combined._load
def fail(name):
    module=load(name)
    if name=='preview_shoreline_mist_water_20261124':
        def apply(stage,plan):raise RuntimeError('injected mist failure')
        module.apply=apply
    return module
combined._load=fail
try:
    combined.apply_stage(s,v,verify_material=False)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:
    assert 'injected mist failure' in str(e),str(e)
assert root.ExportToString()==before
combined._load=load
combined.apply_stage(s,v,verify_material=False)
deck=Sdf.Path('/Research_Water_Level_Deck_20261124')
assert s.GetPrimAtPath(deck) and s.GetPrimAtPath(deck.AppendChild('Researcher_Male')) and s.GetPrimAtPath(deck.AppendChild('Researcher_Female'))
assert s.GetPrimAtPath('/Distant_Shore_Mist_20261124')
meter=deck.AppendChild('Calibrated_Rise_Thermometer')
assert s.GetPrimAtPath(meter)
fill=UsdGeom.Xformable(s.GetPrimAtPath(meter.AppendChild('RiseFill')))
scale=[x.GetAttr() for x in fill.GetOrderedXformOps() if x.GetOpType()==UsdGeom.XformOp.TypeScale][0]
assert abs(scale.Get(1120)[1]-1.5*134.112)<.01
after=root.ExportToString()
try:
    combined.apply_stage(s,v,verify_material=False)
    raise AssertionError('Expected duplicate guard')
except RuntimeError as e:
    assert 'already present' in str(e),str(e)
assert root.ExportToString()==after
print('PASS integrated fog, softened water, researchers, calibrated rise gauge, duplicate guard and exact failure rollback',flush=True)
