import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,UsdShade
import bridge_monitoring_access_response_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift','/SanFrancisco_City_Backdrop','/World/Waterfront_Reference_Models'):s.Load(p)
layer=s.GetRootLayer();before=layer.ExportToString();times=[t for t in range(0,1241,20)];water=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');bridge=s.GetPrimAtPath(m.BRIDGE).GetAttribute('xformOp:translate');oldw=[water.Get(t) for t in times];oldb=[bridge.Get(t) for t in times]
cam=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123');oldcam=UsdGeom.XformCache(0).GetLocalToWorldTransform(cam)
m.apply(s)
assert oldw==[water.Get(t) for t in times] and oldb==[bridge.Get(t) for t in times] and oldcam==UsdGeom.XformCache(0).GetLocalToWorldTransform(cam)
for t in times:
 y=m.bounds(s,m.WATER,t).GetMax()[1]
 for i in (0,1):
  sensor=s.GetPrimAtPath(m.ROOT.AppendPath('PierSensor_%d/WaterlineFloat'%i));actual=UsdGeom.XformCache(t).GetLocalToWorldTransform(sensor).ExtractTranslation()[1];assert abs(actual-y)<.03,(i,t,actual,y)
 bar=s.GetPrimAtPath(m.ROOT.AppendPath('AccessSign/WaterProgress')).GetAttribute('xformOp:scale').Get(t)[0];rise=y-m.bounds(s,m.WATER,0).GetMax()[1];assert abs(bar-max(.1,112.*rise/150.))<.15,(t,bar,rise)
print('PASS bridge and water unchanged; both sensors match water at 63 frames',flush=True)
water0=m.bounds(s,m.WATER,0).GetMax()[1];vals=[(t,m.bounds(s,m.WATER,t).GetMax()[1]-water0) for t in water.GetTimeSamples()];caution=m.crossed(vals,50);closed=m.crossed(vals,70);low=m.bounds(s,m.ROOT.AppendChild('LowLanding'),0).GetMax()[1];assert abs(low-water0-70)<.01
for t,state in ((0,'OPEN'),((caution+closed)/2,'CAUTION'),(closed+1,'CLOSED'),(1240,'CLOSED')):
 actual=[name for name in ('OPEN','CAUTION','CLOSED') if UsdGeom.Imageable(s.GetPrimAtPath(m.ROOT.AppendPath('AccessSign/Status_'+name))).ComputeVisibility(t)!=UsdGeom.Tokens.invisible];assert actual==[state],(t,actual,state)
rot=s.GetPrimAtPath(m.ROOT.AppendChild('AccessGate')).GetAttribute('xformOp:rotateZ');assert rot.Get(0)==90 and abs(rot.Get(closed))<.01 and rot.Get(1240)==0
assert m.bounds(s,m.WATER,0).GetMax()[1]<low and m.bounds(s,m.WATER,1240).GetMax()[1]>low
warn=UsdShade.Shader(s.GetPrimAtPath(m.ROOT.AppendPath('Looks/AccessWarning/Surface'))).GetInput('diffuseColor');assert warn.Get(0)[2]>warn.Get(0)[0] and warn.Get(closed+1)[0]>warn.Get(closed+1)[1]
assert UsdShade.MaterialBindingAPI(s.GetPrimAtPath(m.ROOT.AppendPath('AccessSign/WarningBeacon'))).ComputeBoundMaterial()[0].GetPath()==m.ROOT.AppendPath('Looks/AccessWarning')
print('PASS 50 cm caution, 70 cm closure, gate and modeled access inundation',flush=True)
camera=UsdGeom.Camera(s.GetPrimAtPath(m.CAM)).GetCamera(0);vp=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix()
for p in (m.ROOT.AppendPath('PierSensor_1/SensorHead'),m.ROOT.AppendChild('LowLanding'),m.ROOT.AppendPath('AccessSign/Panel')):
 center=m.bounds(s,p,0).GetMidpoint();q=Gf.Vec4d(center[0],center[1],center[2],1)*vp;assert q[3]>0 and abs(q[0]/q[3])<.92 and abs(q[1]/q[3])<.92,(str(p),tuple(q));print('CAMERA',p,round(q[0]/q[3],3),round(q[1]/q[3],3),flush=True)
print('PASS optional view frames a sensor, access and sign',flush=True)
detail=UsdGeom.Camera(s.GetPrimAtPath(m.DETAIL_CAM)).GetCamera(0);dvp=detail.frustum.ComputeViewMatrix()*detail.frustum.ComputeProjectionMatrix();b=m.bounds(s,m.ROOT.AppendPath('AccessSign/Panel'),0);lo,hi=b.GetMin(),b.GetMax();pts=[]
for x in (lo[0],hi[0]):
 for y in (lo[1],hi[1]):
  for z in (lo[2],hi[2]):
   v=Gf.Vec4d(x,y,z,1)*dvp;assert v[3]>0;pts.append((v[0]/v[3],v[1]/v[3]))
assert max(p[0] for p in pts)-min(p[0] for p in pts)>.25 and all(abs(q)<.9 for p in pts for q in p),pts
print('PASS separate close view frames the status sign',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('Duplicate action should fail')
assert layer.ImportFromString(before) and layer.ExportToString()==before
old=m.req
def injected(stage,path):
 if path==m.ROOT.AppendPath('PierSensor_0/WaterlineFloat'):raise RuntimeError('injected late failure')
 return old(stage,path)
m.req=injected
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('Expected late failure')
assert layer.ExportToString()==before
print('PASS duplicate guard and complete rollback',flush=True)
