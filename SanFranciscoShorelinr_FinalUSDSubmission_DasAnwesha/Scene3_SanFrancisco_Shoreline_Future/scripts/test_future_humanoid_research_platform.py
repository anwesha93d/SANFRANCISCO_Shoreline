import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
import future_humanoid_research_platform as robot
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
w=s.GetPrimAtPath(robot.WATER).GetAttribute('xformOp:translate');keys=w.GetTimeSamples();values=[w.Get(t) for t in keys]
robot.apply(s)
assert keys==w.GetTimeSamples() and values==[w.Get(t) for t in keys]
r=robot.ROOT;asset=r+'/Robot/Asset/Waterfront_Research_Robot_V2/'
shoulder=s.GetPrimAtPath(asset+'Right_upper_arm_structure');elbow=s.GetPrimAtPath(asset+'Right_elbow_bearing');wrist=s.GetPrimAtPath(asset+'Right_wrist_actuator');head=s.GetPrimAtPath(asset+'Head_helmet_shell')
def point(p,t,point=Gf.Vec3d(0,0,0)):return UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p).Transform(point)
assert (point(wrist,0)-point(wrist,500)).GetLength()>25
assert (point(elbow,0)-point(elbow,500)).GetLength()>10
assert head.GetAttribute('xformOp:transform:researchGesture').Get(0)!=head.GetAttribute('xformOp:transform:researchGesture').Get(500)
forearm=s.GetPrimAtPath(asset+'Right_forearm_chassis')
upper_length=(Gf.Vec3d(.267,-.008,1.205)-Gf.Vec3d(.235,0,1.39)).GetLength()
lower_length=(Gf.Vec3d(.285,-.025,1.035)-Gf.Vec3d(.267,-.008,1.205)).GetLength()
for t in (0,200,400,500,650,900,1240):
 assert (point(shoulder,t,Gf.Vec3d(0,0,upper_length))-point(elbow,t)).GetLength()<.02,'upper arm separates from elbow'
 assert (point(forearm,t)-point(elbow,t)).GetLength()<.02,'forearm separates from elbow'
 assert (point(forearm,t,Gf.Vec3d(0,0,lower_length))-point(wrist,t)).GetLength()<.02,'forearm separates from wrist'
assert s.GetPrimAtPath(r+'/SamplingProbe').GetAttribute('xformOp:translate').Get(500)[1]<-30
console=UsdGeom.BBoxCache(Usd.TimeCode(500),['default','render']).ComputeWorldBound(s.GetPrimAtPath(r+'/ConsoleTop')).ComputeAlignedRange();hand=point(wrist,500)
assert console.GetMin()[0]-3<=hand[0]<=console.GetMax()[0]+3 and console.GetMin()[2]<=hand[2]<=console.GetMax()[2]
assert -5<hand[1]-console.GetMax()[1]<12,(hand,console)
for t,sign in ((0,1),(500,-1)):
 tip=UsdGeom.XformCache(t).GetLocalToWorldTransform(s.GetPrimAtPath(r+'/SamplingProbe/Tip')).ExtractTranslation()[1]
 water=1+w.Get(t)[1]-values[0][1]
 assert (tip-water)*sign>10,(t,tip,water)
for t in range(0,1241,20):
 root=UsdGeom.XformCache(t).GetLocalToWorldTransform(s.GetPrimAtPath(r)).ExtractTranslation()
 assert abs((root[1]-(1+w.Get(t)[1]-values[0][1])))<1.21
 assert abs(point(s.GetPrimAtPath(r+'/Robot'),t)[1]-root[1]-39)<.01
assert not s.GetPrimAtPath(r+'/Robot/Asset/env_light').IsActive()
try:robot.apply(s)
except RuntimeError as e:assert 'already exists' in str(e)
else:raise AssertionError('Duplicate guard did not trigger')
print('PASS water preserved; articulated wrist, elbow, head and probe move; platform follows water; source light disabled; duplicate guard')
