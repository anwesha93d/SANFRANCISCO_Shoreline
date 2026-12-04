exec(open('test_combined_humanoid_and_surface_robot.py',encoding='utf-8').read())
import future_robot_flight_and_drone_lights as flight
from pxr import Gf,Usd,UsdGeom
water=s.GetPrimAtPath(flight.WATER).GetAttribute('xformOp:translate');keys=water.GetTimeSamples();values=[water.Get(t) for t in keys]
flying=s.GetPrimAtPath(flight.DRONE).GetAttribute('xformOp:translate');dk=flying.GetTimeSamples();dv=[flying.Get(t) for t in dk]
rig=s.GetPrimAtPath(flight.RIG);move=rig.GetAttribute('xformOp:translate');base=move.Get()
flight.apply(s)
assert water.GetTimeSamples()==keys and [water.Get(t) for t in keys]==values
assert flying.GetTimeSamples()==dk and [flying.Get(t) for t in dk]==dv
assert (move.Get(0)-base).GetLength()<.001 and (move.Get(1240)-base).GetLength()<.001
assert move.Get(250)[1]>base[1]+160
assert abs(move.Get(620)[1]-(base[1]-18))<.01
assert (move.Get(620)-base).GetLength()>300
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0)
projection=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for t in range(0,1241,20):
 xyz=UsdGeom.XformCache(t).GetLocalToWorldTransform(rig).Transform(Gf.Vec3d(0,0,1))
 screen=projection.Transform(xyz)
 assert abs(screen[0])<.95 and abs(screen[1])<.95,(t,screen)
scan=UsdGeom.Imageable(s.GetPrimAtPath(flight.MARK+'/WaterScan')).GetVisibilityAttr()
probe=UsdGeom.Imageable(s.GetPrimAtPath(flight.MARK+'/Hand_Probe')).GetVisibilityAttr()
assert scan.Get(0)=='invisible' and scan.Get(500)=='inherited' and scan.Get(1240)=='invisible'
assert probe.Get(0)=='invisible' and probe.Get(620)=='inherited' and probe.Get(1240)=='invisible'
tip=s.GetPrimAtPath(flight.MARK+'/Hand_Probe/Tip');surf=1+water.Get(620)[1]-values[0][1]
tip_y=UsdGeom.XformCache(620).GetLocalToWorldTransform(tip).ExtractTranslation()[1]
assert abs(tip_y-surf)<15,(tip_y,surf)
shader=s.GetPrimAtPath(flight.MARK+'/DroneStatus/Surface').GetAttribute('inputs:diffuseColor')
assert shader.Get(180)!=shader.Get(500) and shader.Get(500)!=shader.Get(620)
leg=s.GetPrimAtPath(flight.BODY+'/Right_shin_front_armor').GetAttribute('xformOp:transform:flightPose')
assert leg.Get(0)!=leg.Get(500) and leg.Get(0)==leg.Get(1240)
for p in [flight.MARK+'/Hand_Probe',flight.LAB+'/Flying_Robot_Receive_20261128',flight.BODY+'/Mission_Thrusters_20261128']:
 assert s.GetPrimAtPath(p)
try:flight.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('Repeat guard failed')
print('PASS flight takeoff, water sampling, leg motion, status colors, signals, unchanged water and drone motion')
