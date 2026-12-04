from pxr import Usd, UsdGeom, Gf
import future_amber_drone_sample_handoff as amber
import future_robot_water_sample_mission as mission

source = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s = Usd.Stage.Open(source, Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
if not s.GetPrimAtPath(amber.MARK):
    amber.apply(s)
water=s.GetPrimAtPath(mission.WATER).GetAttribute('xformOp:translate')
keys=water.GetTimeSamples(); values=[water.Get(t) for t in keys]
craft_move=s.GetPrimAtPath(mission.CRAFT).GetAttribute('xformOp:translate')
craft_keys=craft_move.GetTimeSamples();craft_old=[craft_move.Get(t) for t in craft_keys]
mission.apply(s)
assert water.GetTimeSamples()==keys and [water.Get(t) for t in keys]==values
for t,old in zip(craft_keys,craft_old):
    v=craft_move.Get(t); assert abs(v[1]-old[1])<.001 and abs((v[0]-old[0])+400)<.001 and abs((v[2]-old[2])-700)<.001
for child in s.GetPrimAtPath(mission.STATION).GetChildren():
    if child.GetName() not in ('Robot','Looks'):
        assert UsdGeom.Imageable(child).ComputeVisibility(600)=='invisible',child.GetPath()
for path in (mission.BODY+'/Mission_Thrusters_20261128', mission.CRAFT+'/ScanPulse'):
    assert all(UsdGeom.Imageable(s.GetPrimAtPath(path)).ComputeVisibility(t)=='invisible' for t in (0,400,600,900,1240)),path
line=UsdGeom.Imageable(s.GetPrimAtPath(mission.OLD+'/RetrievalCable'))
assert line.ComputeVisibility(0)=='invisible' and line.ComputeVisibility(600)=='inherited' and line.ComputeVisibility(900)=='invisible'
vial=s.GetPrimAtPath(mission.OLD+'/SampleVial'); vp=vial.GetAttribute('xformOp:translate'); vis=UsdGeom.Imageable(vial)
assert vis.ComputeVisibility(0)=='invisible' and vis.ComputeVisibility(600)=='inherited'
fill=s.GetPrimAtPath(mission.OLD+'/SampleVial/Water').GetAttribute('xformOp:scale')
assert fill.Get(550)[1]<.05 and fill.Get(625)[1]>.99
for t in (720,900,1120,1240):
    c=UsdGeom.XformCache(t);w=c.GetLocalToWorldTransform(s.GetPrimAtPath(mission.WRIST)).ExtractTranslation()
    assert (Gf.Vec3d(vp.Get(t))-(w+Gf.Vec3d(0,-14,0))).GetLength()<1
    
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0)
proj=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for t in range(0,1241,20):
    c=UsdGeom.XformCache(t);r=c.GetLocalToWorldTransform(s.GetPrimAtPath(mission.RIG)).ExtractTranslation();screen=proj.Transform(r)
    surface=water.Get(t)[1]+1
    assert -32<r[1]-surface<-26,(t,r,surface)
    assert abs(screen[0])<.98 and abs(screen[1])<.98,('robot outside camera',t,screen)
    boxes=UsdGeom.BBoxCache(t,['default','render','proxy'])
    robot_box=boxes.ComputeWorldBound(s.GetPrimAtPath(mission.BODY)).ComputeAlignedRange()
    flight_box=boxes.ComputeWorldBound(s.GetPrimAtPath(amber.DRONE)).ComputeAlignedRange()
    assert not all(robot_box.GetMin()[i]<=flight_box.GetMax()[i] and flight_box.GetMin()[i]<=robot_box.GetMax()[i] for i in range(3)),('robot and flying drone overlap',t)
    if 460<=t<=760:
        b=UsdGeom.BBoxCache(t,['default','render','proxy'])
        a=b.ComputeWorldBound(s.GetPrimAtPath(mission.BODY)).ComputeAlignedRange();d=b.ComputeWorldBound(s.GetPrimAtPath(mission.CRAFT)).ComputeAlignedRange()
        assert not all(a.GetMin()[i]<=d.GetMax()[i] and d.GetMin()[i]<=a.GetMax()[i] for i in range(3)),('robot and craft bounds overlap',t,a,d)
        craft_pos=c.GetLocalToWorldTransform(s.GetPrimAtPath(mission.CRAFT)).ExtractTranslation();p=proj.Transform(craft_pos)
        assert abs(p[0])<.98 and abs(p[1])<.98,('craft outside camera',t,p)
try: mission.apply(s)
except RuntimeError as e: assert 'already' in str(e)
else: raise AssertionError('repeat guard failed')
print('PASS podium hidden, water-level travel, vial handoff, no intersection at sample, camera, original water data')
