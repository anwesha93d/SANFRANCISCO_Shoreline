"""Independently verify placement, samples and guarded edits on an in-memory scene."""
import json
import math
from pxr import Gf, Usd, UsdGeom, UsdPhysics
import install_baked_buoy as b

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path)
assert stage

class V: pass
v=V()
v.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(6500,1700,4500),Gf.Vec3d(0,0,2300),Gf.Vec3d(0,1,0))
fr=Gf.Frustum();fr.SetPerspective(60.,1.5,10.,40000.);v.projection=fr.ComputeProjectionMatrix()
root=stage.GetRootLayer();before=root.ExportToString()
plan=b.preflight(stage,v)
assert root.ExportToString()==before, 'preflight changed the stage'
water=b._bbox(stage,b.WATER,0);lo,hi=water.GetMin(),water.GetMax()
x,z=plan['x'],plan['z']
assert lo[0]+40 <= x <= hi[0]-40 and lo[2]+40 <= z <= hi[2]-40
for time,rect in zip((0,640,1120),plan['screen_bounds']):
    assert -.94<=rect[0]<rect[1]<=.94 and -.88<=rect[2]<rect[3]<=-.12
    for path in b.BLOCKERS:
        obstacle=b._bbox(stage,path,time)
        a,c=obstacle.GetMin(),obstacle.GetMax()
        assert not (a[0]-60<=x<=c[0]+60 and a[2]-60<=z<=c[2]+60), str(path)
        screen=b._rect(v.view,v.projection,b._corners(a,c))
        assert not b._overlap(rect,screen),str(path)

b.apply(stage,plan)
buoy=stage.GetPrimAtPath(b.BUOY)
move=buoy.GetAttribute('xformOp:translate')
assert move.GetTimeSamples()==list(map(float,range(1241)))
for frame,expected in enumerate(plan['samples']):
    p=move.Get(frame)
    assert abs(p[0]-x)<1e-8 and abs(p[2]-z)<1e-8
    assert abs(p[1]-(plan['water_top']+expected))<1e-8
assert abs((move.Get(1240)[1]-b._bbox(stage,b.WATER,1240).GetMax()[1])-(move.Get(0)[1]-water.GetMax()[1]))<2
assert not buoy.HasAPI(UsdPhysics.RigidBodyAPI), 'baked buoy would conflict with a live rigid body'
assert stage.RemovePrim(b.BUOY)
assert root.ExportToString()==before, 'removing the group did not restore exactly'

# Simulate a user-edited unsaved water key; preflight must refuse without edits.
water_attr=stage.GetPrimAtPath(b.WATER).GetAttribute('xformOp:translate')
p=water_attr.Get(640);water_attr.Set(Gf.Vec3d(p[0],p[1]+2,p[2]),640)
edited=root.ExportToString()
try:
    b.preflight(stage,v)
    raise AssertionError('edited water curve was accepted')
except RuntimeError as error:
    assert 'Water movement differs' in str(error)
assert root.ExportToString()==edited, 'failed preflight changed the edited scene'
assert root.ImportFromString(before)
print('PASS independent: all 1241 baked samples; three-frame projection and clearance; exact removal; unsaved water change rejected')
