import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import future_side_glass_waterline_correction as glass
import future_aerial_drone_and_manta as robots
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
w=s.GetPrimAtPath(glass.WATER).GetAttribute('xformOp:translate');keys=w.GetTimeSamples();initial=[w.Get(t) for t in keys]
glass.apply(s);robots.apply(s)
assert w.GetTimeSamples()==keys and [w.Get(t) for t in keys]==initial
for side in (0,1):
 m=UsdGeom.Mesh(s.GetPrimAtPath(glass.ROOT+'/Glass_%d'%side));assert UsdGeom.Imageable(s.GetPrimAtPath(glass.ROOT+'/Fill_%d'%side)).ComputeVisibility()=='invisible'
 for t in range(0,1241):
  pts=m.GetPointsAttr().Get(t);surface=1+w.Get(t)[1]-initial[0][1]
  assert pts[0][1]+.002>=min(pts[1][1],surface),(t,pts[0],surface)
  assert pts[0][1]<=pts[1][1]+.002
dr=s.GetPrimAtPath(robots.ROOT+'/Survey_Drone').GetAttribute('xformOp:translate')
mt=s.GetPrimAtPath(robots.ROOT+'/Manta_Robot').GetAttribute('xformOp:translate')
probe=s.GetPrimAtPath(robots.ROOT+'/Survey_Drone/Probe').GetAttribute('xformOp:translate')
pad=s.GetPrimAtPath(robots.ROOT+'/Lab_Landing_Pad').GetAttribute('xformOp:translate')
for t in range(0,1241,5):
 surface=1+w.Get(t)[1]-initial[0][1]
 assert abs(mt.Get(t)[1]-surface)<7
 assert dr.Get(t)[1]>=surface+13
assert abs(dr.Get(0)[1]-pad.Get(0)[1]-22)<.01
assert abs(dr.Get(1240)[1]-pad.Get(1240)[1]-22)<.01
assert probe.Get(670)[1]<-10
assert dr.Get(600)[1]<dr.Get(370)[1]-100
beacon=UsdGeom.Imageable(s.GetPrimAtPath(robots.LAB+'/Robot_Sample_Received_20261128')).GetVisibilityAttr()
assert any(beacon.Get(t)=='inherited' for t in range(650,850,5))
for mod in (glass,robots):
 try:mod.apply(s)
 except RuntimeError as e:assert 'already' in str(e)
 else:raise AssertionError('Duplicate guard failed')
print('PASS: glass follows waterline, old fill hidden, data preserved, drone lands and samples, manta follows surface, lab signal, duplicate guards')
