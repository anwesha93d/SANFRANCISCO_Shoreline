import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom
import bridge_monitoring_access_response_20261126 as previous
import bring_bridge_access_display_closer_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift'):s.Load(p)
if not s.GetPrimAtPath(previous.ROOT):previous.apply(s)
layer=s.GetRootLayer();before=layer.ExportToString();times=range(0,1241,40)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');bridge=s.GetPrimAtPath(m.BRIDGE).GetAttribute('xformOp:translate');gate=s.GetPrimAtPath(m.ROOT.AppendChild('AccessGate')).GetAttribute('xformOp:rotateZ');fill=s.GetPrimAtPath(m.SIGN.AppendChild('WaterProgress')).GetAttribute('xformOp:scale')
prior=[(water.Get(t),bridge.Get(t),gate.Get(t),fill.Get(t),tuple(UsdGeom.Imageable(s.GetPrimAtPath(m.SIGN.AppendChild('Status_'+n))).ComputeVisibility(t) for n in ('OPEN','CAUTION','CLOSED'))) for t in times]
sign=s.GetPrimAtPath(m.SIGN);orig=UsdGeom.XformCache(0).GetLocalToWorldTransform(sign).ExtractTranslation();first=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);vp=first.frustum.ComputeViewMatrix()*first.frustum.ComputeProjectionMatrix()
def xscreen(p):
 q=Gf.Vec4d(p[0],p[1],p[2],1)*vp;assert q[3]>0;return q[0]/q[3]
oldx=xscreen(orig);m.apply(s);now=UsdGeom.XformCache(0).GetLocalToWorldTransform(sign).ExtractTranslation();newx=xscreen(now)
assert abs(newx)<.9 and abs(newx)<abs(oldx)-.5,(oldx,newx)
panel=m.bounds(s,m.SIGN.AppendChild('Panel'),0);lo,hi=panel.GetMin(),panel.GetMax()
for x in (lo[0],hi[0]):
 for y in (lo[1],hi[1]):
  for z in (lo[2],hi[2]):assert abs(xscreen((x,y,z)))<.98
assert s.GetPrimAtPath(m.MARK.AppendChild('DeckBracket'))
nowdata=[(water.Get(t),bridge.Get(t),gate.Get(t),fill.Get(t),tuple(UsdGeom.Imageable(s.GetPrimAtPath(m.SIGN.AppendChild('Status_'+n))).ComputeVisibility(t) for n in ('OPEN','CAUTION','CLOSED'))) for t in times]
assert prior==nowdata
camera=UsdGeom.Camera(s.GetPrimAtPath(m.CAM)).GetCamera(0);dv=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix();mid=panel.GetMidpoint();q=Gf.Vec4d(mid[0],mid[1],mid[2],1)*dv;assert q[3]>0 and abs(q[0]/q[3])<.3 and abs(q[1]/q[3])<.3
print('PASS display moves into the main camera view:',round(oldx,3),'to',round(newx,3),flush=True)
print('PASS bridge-mounted bracket, matching close camera, and existing warning/gate/water animation',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate move was not rejected')
assert layer.ImportFromString(before) and layer.ExportToString()==before
oldreq=m.req
def fail(stage,path):
 if stage.GetPrimAtPath(m.MARK) and path==m.ROOT.AppendPath('Looks/Housing'):raise RuntimeError('injected failure')
 return oldreq(stage,path)
m.req=fail
try:m.apply(s)
except RuntimeError as e:assert 'injected failure' in str(e)
else:raise AssertionError('expected failure')
assert layer.ExportToString()==before
print('PASS duplicate guard and full rollback',flush=True)
