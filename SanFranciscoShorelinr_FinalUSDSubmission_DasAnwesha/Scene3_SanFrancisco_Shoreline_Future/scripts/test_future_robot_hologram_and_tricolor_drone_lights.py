from pxr import UsdGeom,Gf
exec(open('test_future_facing_robot_drone_lights_wider_water.py',encoding='utf-8').read())
import future_robot_hologram_and_tricolor_drone_lights as update2
keys=wa.GetTimeSamples();values=[wa.Get(t) for t in keys]
update2.apply(s)
assert wa.GetTimeSamples()==keys and [wa.Get(t) for t in keys]==values
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);bounds=UsdGeom.BBoxCache(t,['default','render','proxy']);lm=c.GetLocalToWorldTransform(s.GetPrimAtPath(update2.LAB));inverse=lm.GetInverse()
 robot=bounds.ComputeWorldBound(s.GetPrimAtPath(update2.BODY)).ComputeAlignedRange();ri=interval(robot)
 for name in ('Researcher_Male','Researcher_Female'):
  pi=interval(bounds.ComputeWorldBound(s.GetPrimAtPath(update2.LAB+'/'+name)).ComputeAlignedRange());assert ri[0]>pi[1]+.005,('camera overlap',t,name,ri,pi)
 rb=bounds.ComputeWorldBound(s.GetPrimAtPath(update2.BODY));rb.Transform(inverse);r=rb.ComputeAlignedRange()
 for path in (update2.LAB+'/ResearchStation/TableTop',update2.LAB+'/Future_Research_Lab_20261126/SideConsole',update2.LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase',update2.LAB+'/Holographic_Research_20261126/EntryRailLong',update2.LAB+'/Deck/OuterRail'):
  b=bounds.ComputeWorldBound(s.GetPrimAtPath(path));b.Transform(inverse);ob=b.ComputeAlignedRange();assert not all(r.GetMin()[i]<=ob.GetMax()[i] and ob.GetMin()[i]<=r.GetMax()[i] for i in range(3)),('robot intersects',t,path,r,ob)
 feet=[bounds.ComputeWorldBound(s.GetPrimAtPath(update2.BODY+'/'+n)).ComputeAlignedRange().GetMin()[1] for n in ('Left_anti_slip_sole','Right_anti_slip_sole')]
 assert abs(min(feet)-lm.ExtractTranslation()[1])<1,(t,feet)
 if t in (0,620):
  f=inverse.TransformDir(c.GetLocalToWorldTransform(s.GetPrimAtPath(update2.RIG)).TransformDir(Gf.Vec3d(0,-1,0)))
  assert (f[0]>90 if t==0 else f[0]<-90),(t,f)
def dist(t):
 c=UsdGeom.XformCache(t);return (c.GetLocalToWorldTransform(s.GetPrimAtPath(update2.RIG)).ExtractTranslation()-c.GetLocalToWorldTransform(s.GetPrimAtPath(update2.GLOBE)).ExtractTranslation()).GetLength()
assert dist(620)+25<dist(0),(dist(0),dist(620))
for drone in ('Patrol','Survey'):
 for color,channel in (('Red',0),('Green',1),('Amber',0)):
  a=s.GetPrimAtPath(update2.MARK+'/'+drone+color+'/Surface').GetAttribute('inputs:emissiveColor');v=[a.Get(t)[channel] for t in range(0,1241,3)]
  assert max(v)>1.0 and min(v)<.02,(drone,color,min(v),max(v))
assert s.GetPrimAtPath(update2.GLOBE+'/MovingScanSlice_20261129/Ring')
scan=s.GetPrimAtPath(update2.GLOBE+'/MovingScanSlice_20261129').GetAttribute('xformOp:translate')
assert abs(scan.Get(0)[1]-scan.Get(60)[1])>5
try:update2.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS robot intro, approach, footing and clearance; animated hologram; tricolour lights and preserved water')
