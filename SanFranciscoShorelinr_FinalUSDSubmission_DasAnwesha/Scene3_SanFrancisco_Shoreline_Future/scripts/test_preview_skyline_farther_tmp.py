import sys
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import preview_skyline_farther as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
c=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Highlight_Camera'));camera=c.GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(c.GetPrim())
class View:pass
v=View();v.view=camera.frustum.ComputeViewMatrix();v.projection=camera.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer(); before=root.ExportToString()
plan=m.preflight(s,v);print('PLAN',plan['selected'],flush=True)
m.apply(s,plan)
assert all(r<.88 for r in plan['selected'][3])
try:m.preflight(s,v);raise AssertionError('Duplicate was not blocked')
except RuntimeError:pass
m.rollback(s,plan);assert root.ExportToString()==before
plan=m.preflight(s,v);actual=plan['helper']._snapshot;calls=[0]
def changed(stage):
    calls[0]+=1
    return actual(stage) if calls[0]==1 else ('injected mismatch',)
plan['helper']._snapshot=changed
try:m.apply(s,plan);raise AssertionError('Expected failure')
except RuntimeError as e:assert 'animation changed' in str(e),str(e)
assert root.ExportToString()==before
print('PASS injected failure restored the entire prior layer',flush=True)
assert s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront').GetAttribute('userProperties:subtleSkylineAndCasualMan20261123')
assert s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement').GetAttribute('xformOp:transform:skylineDepth20261123b')
print('PASS with both earlier skyline previews already present in saved stage',flush=True)
print('PASS stronger city and hill reduction, ground alignment, animation unchanged, duplicate guard and exact restore',flush=True)
