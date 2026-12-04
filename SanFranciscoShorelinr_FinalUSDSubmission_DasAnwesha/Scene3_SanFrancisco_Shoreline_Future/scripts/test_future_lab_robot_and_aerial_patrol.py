from pxr import Usd,UsdGeom,Gf
import future_amber_drone_sample_handoff as amber
import future_robot_water_sample_mission as water
import future_lab_robot_sample_assistant as lab
import future_lab_robot_and_aerial_patrol as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
if not s.GetPrimAtPath(amber.MARK):amber.apply(s)
if not s.GetPrimAtPath(water.MARK):water.apply(s)
if not s.GetPrimAtPath(lab.MARK):lab.apply(s)
wa=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');keys=wa.GetTimeSamples();saved=[wa.Get(t) for t in keys]
survey=s.GetPrimAtPath(m.SURVEY);survey_move=survey.GetAttribute('xformOp:translate');sk=survey_move.GetTimeSamples();sv=[survey_move.Get(t) for t in sk]
m.apply(s)
assert wa.GetTimeSamples()==keys and [wa.Get(t) for t in keys]==saved
assert survey_move.GetTimeSamples()==sk and [survey_move.Get(t) for t in sk]==sv
for path in (m.OLD+'/SampleVial',m.OLD+'/RetrievalCable',m.LAB_UPDATE+'/TransferGuide',m.SURVEY+'/Probe',m.CRAFT+'/ScanPulse',m.LAB+'/Lab_Robot_Equipment_20261129/ReceivingDock'):
 image=UsdGeom.Imageable(s.GetPrimAtPath(path))
 assert all(image.ComputeVisibility(t)=='invisible' for t in range(0,1241,20)),path
craft=s.GetPrimAtPath(m.CRAFT);move=craft.GetAttribute('xformOp:translate');yaw=craft.GetAttribute('xformOp:rotateY')
first,last=move.Get(0),move.Get(1240)
assert abs(first[0]-last[0])<.001 and abs(first[2]-last[2])<.001
assert abs(abs(yaw.Get(1240)-yaw.Get(0))-360)<.01
positions=[move.Get(t) for t in range(0,1241,5)]
assert max(p[2] for p in positions)-min(p[2] for p in positions)>2000
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);bc=UsdGeom.BBoxCache(t,['default','render','proxy'])
 drone=bc.ComputeWorldBound(craft).ComputeAlignedRange();flying=bc.ComputeWorldBound(survey).ComputeAlignedRange()
 assert not all(drone.GetMin()[i]<=flying.GetMax()[i] and flying.GetMin()[i]<=drone.GetMax()[i] for i in range(3)),('aircraft intersect',t,drone,flying)
 for n in ('/Separate_Scientist_Podium_20261126/Deck/Platform',m.DECK):
  deck=bc.ComputeWorldBound(s.GetPrimAtPath(n)).ComputeAlignedRange()
  assert drone.GetMin()[1]>deck.GetMax()[1]+250,(t,drone,deck)
 body=bc.ComputeWorldBound(s.GetPrimAtPath(m.BODY)).ComputeAlignedRange()
 for path in (m.LAB+'/ResearchStation/TableTop',m.LAB+'/Future_Research_Lab_20261126/SideConsole',m.LAB+'/Lab_Robot_Equipment_20261129/AnalyserBase'):
  b=bc.ComputeWorldBound(s.GetPrimAtPath(path)).ComputeAlignedRange()
  assert not all(body.GetMin()[i]<=b.GetMax()[i] and b.GetMin()[i]<=body.GetMax()[i] for i in range(3)),('robot intersects lab equipment',t,path)
 for name in ('Researcher_Male','Researcher_Female'):
  b=bc.ComputeWorldBound(s.GetPrimAtPath(m.LAB+'/'+name)).ComputeAlignedRange()
  assert not all(body.GetMin()[i]<=b.GetMax()[i] and b.GetMin()[i]<=body.GetMax()[i] for i in range(3)),('robot collides with scientist',t,name)
for path in (m.CRAFT+'/Aerial_Upgrade_20261129/LiftPod_0',m.SURVEY+'/Futuristic_Upgrade_20261129/RotorAccent_0'):
 assert s.GetPrimAtPath(path)
a=s.GetPrimAtPath(m.BODY+'/Right_wrist_actuator').GetAttribute('xformOp:transform:researchGesture')
assert a.Get(650)!=a.Get(720)
try:m.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS samples hidden, drone continuous patrol and clearance, lab work, upgrades and preserved water')
