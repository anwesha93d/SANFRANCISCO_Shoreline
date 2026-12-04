import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom
import bridge_monitoring_access_response_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift'):s.Load(p)
if not s.GetPrimAtPath(m.ROOT):m.apply(s)
for path in (m.ROAD,m.ROOT.AppendChild('AccessSign'),m.ROOT.AppendPath('AccessSign/Panel'),m.ROOT.AppendPath('PierSensor_1/SensorHead'),m.ROOT.AppendChild('LowLanding')):
 p=s.GetPrimAtPath(path);b=m.bounds(s,path,0);print('POS',path,tuple(round(v,1) for v in b.GetMin()),tuple(round(v,1) for v in b.GetMax()),[(str(o.GetOpName()),str(o.Get())) for o in UsdGeom.Xformable(p).GetOrderedXformOps()],flush=True)
for path in ('/Waterfront_Full_View_Camera_20261123',str(m.CAM),str(m.DETAIL_CAM)):
 p=s.GetPrimAtPath(path);cam=UsdGeom.Camera(p).GetCamera(0);vp=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
 for name,pos in [('sensor',m.bounds(s,m.ROOT.AppendPath('PierSensor_1/SensorHead'),0).GetMidpoint()),('sign',m.bounds(s,m.ROOT.AppendPath('AccessSign/Panel'),0).GetMidpoint())]+[('candidate'+str(z),Gf.Vec3d(-2262,300,z)) for z in (4500,4700,4850,5000,5250,5500,5800,6200,6800)]:
  q=Gf.Vec4d(pos[0],pos[1],pos[2],1)*vp
  if q[3]>0:print('SCREEN',path,name,round(q[0]/q[3],3),round(q[1]/q[3],3),flush=True)
