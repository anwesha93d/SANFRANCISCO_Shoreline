import sys
from pathlib import Path
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf,UsdGeom
import preview_waterfront_updates_20261123 as previous
import preview_left_display_skyline_variety as m
folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
previous.FOLDER=folder;m.SCRIPTS=folder
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/Golden_Gate_Bridge_Connected','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
prim=s.GetPrimAtPath('/Waterfront_Highlight_Camera'); assert prim
camera=UsdGeom.Camera(prim).GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(prim)
class View:pass
v=View();v.view=camera.frustum.ComputeViewMatrix();v.projection=camera.frustum.ComputeProjectionMatrix()
print('APPLY PREVIOUS PREVIEW',flush=True);previous.apply_stage(s,v)
assert UsdGeom.Imageable(s.GetPrimAtPath('/Waterfront_Pedestrian_Preview/Person_03_male/Character')).ComputeVisibility(0)!='invisible'
root=s.GetRootLayer();baseline=root.ExportToString();actual_load=m._load
def failing(name):
 module=actual_load(name)
 if name=='preview_clothing_variety':
  def fail(stage,plan):raise RuntimeError('Injected failure after display and skyline edits')
  module.apply=fail
 return module
m._load=failing
try:m.apply_stage(s,v);raise AssertionError('Expected injected failure')
except RuntimeError as e:assert 'Injected failure' in str(e),str(e)
assert root.ExportToString()==baseline,'Failed transaction changed the scene.'
print('FAILURE ROLLBACK PASS',flush=True)
m._load=actual_load;m.apply_stage(s,v)
assert s.GetPrimAtPath('/Waterfront_Pedestrian_Preview/Person_03_male').GetAttribute('userProperties:rustJacketPreview20261123')
print('ALL COMBINED PREVIEW PASS',flush=True)
