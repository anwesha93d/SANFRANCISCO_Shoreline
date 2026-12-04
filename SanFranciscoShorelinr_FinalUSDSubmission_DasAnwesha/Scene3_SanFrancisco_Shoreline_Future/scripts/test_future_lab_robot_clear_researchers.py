from pxr import UsdGeom,Gf
exec(open('test_future_lab_robot_and_aerial_patrol.py',encoding='utf-8').read())
import future_raise_surveillance_drone as raised
if not s.GetPrimAtPath(raised.MARK):raised.apply(s)
import future_lab_robot_clear_researchers as clear
water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys]
flight_keys=move.GetTimeSamples();flight_values=[move.Get(t) for t in flight_keys]
clear.apply(s)
assert wa.GetTimeSamples()==water_keys and [wa.Get(t) for t in water_keys]==water_values
assert move.GetTimeSamples()==flight_keys and [move.Get(t) for t in flight_keys]==flight_values
camera=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0)
proj=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix()
def interval(box):
 lo,hi=box.GetMin(),box.GetMax()
 points=[proj.Transform(Gf.Vec3d(x,y,z)) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
 return min(p[0] for p in points),max(p[0] for p in points)
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);bounds=UsdGeom.BBoxCache(t,['default','render','proxy'])
 robot=bounds.ComputeWorldBound(s.GetPrimAtPath(clear.BODY)).ComputeAlignedRange();ri=interval(robot)
 for name in ('Researcher_Male','Researcher_Female'):
  person=bounds.ComputeWorldBound(s.GetPrimAtPath(clear.LAB+'/'+name)).ComputeAlignedRange();pi=interval(person)
  assert ri[0]>pi[1]+.005,('camera overlap',t,name,ri,pi)
 inverse=c.GetLocalToWorldTransform(s.GetPrimAtPath(clear.LAB)).GetInverse()
 rb=bounds.ComputeWorldBound(s.GetPrimAtPath(clear.BODY));rb.Transform(inverse);local_robot=rb.ComputeAlignedRange()
 for path in (clear.LAB+'/ResearchStation/TableTop',clear.LAB+'/Future_Research_Lab_20261126/SideConsole',clear.LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase',clear.LAB+'/Holographic_Research_20261126/EntryRailLong',clear.LAB+'/Deck/SideRail_R',clear.LAB+'/Deck/OuterRail'):
  bb=bounds.ComputeWorldBound(s.GetPrimAtPath(path));bb.Transform(inverse);ob=bb.ComputeAlignedRange()
  assert not all(local_robot.GetMin()[i]<=ob.GetMax()[i] and ob.GetMin()[i]<=local_robot.GetMax()[i] for i in range(3)),('robot collides',t,path,local_robot,ob)
 soles=[bounds.ComputeWorldBound(s.GetPrimAtPath(clear.BODY+'/'+n)).ComputeAlignedRange().GetMin()[1] for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 floor=c.GetLocalToWorldTransform(s.GetPrimAtPath(clear.LAB)).ExtractTranslation()[1]
 assert abs(min(soles)-floor)<1,(t,soles,floor)
 assert ri[0]>-1 and ri[1]<1,(t,ri)
assert s.GetPrimAtPath(clear.LAB+'/Robot_Work_Hologram_20261129/ScanLine/Line')
arm=s.GetPrimAtPath(clear.BODY+'/Right_wrist_actuator').GetAttribute('xformOp:transform:researchGesture')
assert arm.Get(600)!=arm.Get(650)
try:clear.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS both scientists visible, deck contact, lab clearance, animated hologram and preserved water')
