"""In-memory installation checks with a synthetic camera; no user file saved."""
import math
from pxr import Gf, Usd, UsdGeom
import install_baked_buoy as m

src = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage = Usd.Stage.Open(src)
assert stage

class View:
    pass

view=View()
view.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(6500,1700,4500),Gf.Vec3d(0,0,2300),Gf.Vec3d(0,1,0))
frustum=Gf.Frustum()
frustum.SetPerspective(60.,1.5,10.,40000.)
view.projection=frustum.ComputeProjectionMatrix()
before=stage.GetRootLayer().ExportToString()
plan=m.preflight(stage,view)
print('Synthetic viewport candidate:',plan['x'],plan['z'],plan['screen_bounds'])
assert not stage.GetPrimAtPath(m.BUOY)
original_snapshot=m._scene_snapshot
def fail_after_edits(stage):
    raise RuntimeError('injected late failure')
m._scene_snapshot=fail_after_edits
try:
    m.apply(stage,plan)
    raise AssertionError('The simulated late failure did not fire')
except RuntimeError as error:
    assert 'injected late failure' in str(error)
finally:
    m._scene_snapshot=original_snapshot
assert stage.GetRootLayer().ExportToString()==before
assert not stage.GetPrimAtPath(m.BUOY)
plan=m.preflight(stage,view)
m.apply(stage,plan)
body=stage.GetPrimAtPath(m.BUOY)
assert body and len(body.GetAttribute('xformOp:translate').GetTimeSamples())==1241
assert m._scene_snapshot(stage)==plan['snapshot']
assert abs((body.GetAttribute('xformOp:translate').Get(1240)[1]-plan['water_top']-m.RISES[-1])-plan['samples'][0])<2
try:
    m.preflight(stage,view)
    raise AssertionError('Duplicate was not rejected')
except RuntimeError as error:
    assert 'already present' in str(error)
assert stage.GetRootLayer().ImportFromString(before)
assert stage.GetRootLayer().ExportToString()==before
print('PASS: camera-guarded in-memory installation, 1241 physics samples, unchanged scene, repeat check and exact restoration')
