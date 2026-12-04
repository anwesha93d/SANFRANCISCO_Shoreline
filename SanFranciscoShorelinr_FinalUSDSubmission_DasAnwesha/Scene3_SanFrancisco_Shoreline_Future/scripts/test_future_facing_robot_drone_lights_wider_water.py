from pxr import UsdGeom,Gf
exec(open('test_future_lab_robot_clear_researchers.py',encoding='utf-8').read())
import future_facing_robot_drone_lights_wider_water as update
w=s.GetPrimAtPath(update.WATER);water_before=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(w).ComputeAlignedRange();scale=w.GetAttribute('xformOp:scale');old_scale=scale.Get();keys=wa.GetTimeSamples();values=[wa.Get(t) for t in keys]
update.apply(s)
new_scale=scale.Get();assert abs(new_scale[0]/old_scale[0]-1.5)<1e-6 and new_scale[1]==old_scale[1] and abs(new_scale[2]/old_scale[2]-1.5)<1e-6
assert wa.GetTimeSamples()==keys and [wa.Get(t) for t in keys]==values
water_after=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(w).ComputeAlignedRange()
for i in (0,2):assert water_after.GetMin()[i]<water_before.GetMin()[i] and water_after.GetMax()[i]>water_before.GetMax()[i],(water_before,water_after)
assert abs(water_after.GetMax()[1]-water_before.GetMax()[1])<.01
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);bounds=UsdGeom.BBoxCache(t,['default','render','proxy']);lm=c.GetLocalToWorldTransform(s.GetPrimAtPath(update.LAB));inverse=lm.GetInverse()
 robot=bounds.ComputeWorldBound(s.GetPrimAtPath(update.BODY)).ComputeAlignedRange();ri=interval(robot)
 for name in ('Researcher_Male','Researcher_Female'):
  pi=interval(bounds.ComputeWorldBound(s.GetPrimAtPath(update.LAB+'/'+name)).ComputeAlignedRange());assert ri[0]>pi[1]+.005,('camera overlap',t,name,ri,pi)
 f=inverse.TransformDir(c.GetLocalToWorldTransform(s.GetPrimAtPath(update.RIG)).TransformDir(Gf.Vec3d(0,-1,0)))
 assert f[0]>90,('robot does not face camera',t,f)
 rb=bounds.ComputeWorldBound(s.GetPrimAtPath(update.BODY));rb.Transform(inverse);local_robot=rb.ComputeAlignedRange()
 for path in (update.LAB+'/ResearchStation/TableTop',update.LAB+'/Future_Research_Lab_20261126/SideConsole',update.LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase',update.LAB+'/Holographic_Research_20261126/EntryRailLong',update.LAB+'/Deck/OuterRail'):
  bb=bounds.ComputeWorldBound(s.GetPrimAtPath(path));bb.Transform(inverse);ob=bb.ComputeAlignedRange()
  assert not all(local_robot.GetMin()[i]<=ob.GetMax()[i] and ob.GetMin()[i]<=local_robot.GetMax()[i] for i in range(3)),('robot intersects',t,path,local_robot,ob)
 feet=[bounds.ComputeWorldBound(s.GetPrimAtPath(update.BODY+'/'+n)).ComputeAlignedRange().GetMin()[1] for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 assert abs(min(feet)-lm.ExtractTranslation()[1])<1,(t,feet)
for path in (update.CRAFT,update.SURVEY):
 assert len(s.GetPrimAtPath(path+'/Blinking_Sensors_20261129').GetChildren())==4
em=s.GetPrimAtPath(update.MARK+'/AmberBlink/Surface').GetAttribute('inputs:emissiveColor')
assert max(em.Get(t)[0] for t in range(0,1241,5))-min(em.Get(t)[0] for t in range(0,1241,5))>.5
try:update.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS camera-facing robot and clearance, blinking sensors, reflective materials, wider water and preserved animation')
