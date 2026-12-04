import sys
from pathlib import Path
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, Sdf, Gf
import preview_waterfront_updates_20261123 as m
m.FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/Golden_Gate_Bridge_Connected','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
class V:pass
v=V();c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=20.25;c.focalLength=35
root=s.GetRootLayer();before=root.ExportToString();found=False
for z in (1800,2500,3500,4500,6000):
 for x in (4000,6000,9000):
  v.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(x,600,z),Gf.Vec3d(-1000,160,2400),Gf.Vec3d(0,1,0));c.transform=v.view.GetInverse();v.projection=c.frustum.ComputeProjectionMatrix()
  try:
   mods=[m.load('d','display_rise_signal.py'),m.load('b','buoy_wave_preview.py'),m.load('s','skyline_casual_preview.py')]
   mods[0].preflight(s,v);mods[1].preflight(s);mods[2].preflight(s,v)
   found=True;break
  except RuntimeError as e: print('skip',str(e))
 if found:break
assert found,'No viable synthetic view'
real=m.load
def fail(name,filename):
 mod=real(name,filename)
 if filename=='skyline_casual_preview.py':
  def bad(stage,plan):raise RuntimeError('injected failure')
  mod.apply=bad
 return mod
m.load=fail
try:m.apply_stage(s,v);raise AssertionError('Expected failure')
except RuntimeError as e:assert 'injected failure' in str(e)
assert root.ExportToString()==before,'failure did not restore stage'
m.load=real
m.apply_stage(s,v)
assert s.GetPrimAtPath('/SeaLevelDisplay_Installed/RiseProgressSignal')
assert s.GetPrimAtPath('/SeaLevelBuoy_PhysX_Baked').GetAttribute('userProperties:illustrativeWaveBob20261123')
assert s.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront').GetAttribute('userProperties:subtleSkylineAndCasualMan20261123')
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS combined preview and injected-failure exact rollback; scene not saved')
