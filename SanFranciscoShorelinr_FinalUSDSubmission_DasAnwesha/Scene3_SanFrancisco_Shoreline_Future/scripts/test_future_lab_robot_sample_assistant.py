import os
from pxr import Usd,UsdGeom,Gf
import future_amber_drone_sample_handoff as amber
import future_robot_water_sample_mission as water_mission
import future_lab_robot_sample_assistant as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
if not s.GetPrimAtPath(amber.MARK):amber.apply(s)
if not os.environ.get('SKIP_WATER_MISSION') and not s.GetPrimAtPath(water_mission.MARK):water_mission.apply(s)
w=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');wk=w.GetTimeSamples();wv=[w.Get(t) for t in wk]
m.apply(s)
assert w.GetTimeSamples()==wk and [w.Get(t) for t in wk]==wv
v=s.GetPrimAtPath(m.OLD+'/SampleVial');vp=v.GetAttribute('xformOp:translate')
for t in (410,500,600):
 c=UsdGeom.XformCache(t);p=c.GetLocalToWorldTransform(s.GetPrimAtPath(m.WRIST)).ExtractTranslation()+Gf.Vec3d(0,-14,0)
 assert (Gf.Vec3d(vp.Get(t))-p).GetLength()<1,(t,p,vp.Get(t))
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);inv=c.GetLocalToWorldTransform(s.GetPrimAtPath(m.LAB)).GetInverse()
 b=UsdGeom.BBoxCache(t,['default','render','proxy']);feet=[]
 for n in ('Left_anti_slip_sole','Right_anti_slip_sole'):
  p=s.GetPrimAtPath(m.BODY+'/'+n);box=b.ComputeWorldBound(p).ComputeAlignedRange();feet.append(box.GetMin()[1])
 floor=c.GetLocalToWorldTransform(s.GetPrimAtPath(m.LAB)).ExtractTranslation()[1]
 assert abs(min(feet)-floor)<1,(t,feet,floor)
 r=inv.Transform(c.GetLocalToWorldTransform(s.GetPrimAtPath(m.RIG)).ExtractTranslation())
 assert abs(r[0])<210 and abs(r[2])<210,(t,r)
 body=b.ComputeWorldBound(s.GetPrimAtPath(m.BODY)).ComputeAlignedRange()
 for path in (m.LAB+'/ResearchStation/TableTop',m.LAB+'/Future_Research_Lab_20261126/SideConsole',m.LAB+'/Lab_Robot_Equipment_20261129/ReceivingDock',m.LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase'):
  obstacle=b.ComputeWorldBound(s.GetPrimAtPath(path)).ComputeAlignedRange()
  assert not all(body.GetMin()[i]<=obstacle.GetMax()[i] and obstacle.GetMin()[i]<=body.GetMax()[i] for i in range(3)),('robot and lab equipment overlap',t,path)
 for name in ('Researcher_Male','Researcher_Female'):
  sb=b.ComputeWorldBound(s.GetPrimAtPath(m.LAB+'/'+name)).ComputeAlignedRange()
  assert not all(body.GetMin()[i]<=sb.GetMax()[i] and sb.GetMin()[i]<=body.GetMax()[i] for i in range(3)),('robot and researcher overlap',t,name)
camera=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);projection=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix()
for t in range(0,1241,40):
 p=UsdGeom.XformCache(t).GetLocalToWorldTransform(s.GetPrimAtPath(m.RIG)).ExtractTranslation();p=projection.Transform(p)
 assert abs(p[0])<.98 and abs(p[1])<.98,(t,p)
try:m.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS lab placement, foot contact, gestures, handoff, clearance, camera and existing water')
