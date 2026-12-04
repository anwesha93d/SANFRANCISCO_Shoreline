import sys
from pxr import Usd, Sdf, Gf
import skyline_casual_preview as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/Golden_Gate_Bridge_Connected','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
class V: pass
v=V(); c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=20.25;c.focalLength=35
before=s.GetRootLayer().ExportToString();found=False
for z in (1800,2500,3500,4500,6000):
 for x in (4000,6000,9000):
  v.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(x,600,z),Gf.Vec3d(-1000,160,2400),Gf.Vec3d(0,1,0));c.transform=v.view.GetInverse();v.projection=c.frustum.ComputeProjectionMatrix()
  try:p=m.preflight(s,v)
  except RuntimeError as e: print('skip',str(e));continue
  print('plan',p['delta']);m.apply(s,p)
  for t in range(1241):
   q=p['tr'].Get(t);o=p['positions'][t];assert abs(q[0]-o[0])<1e-5 and abs(q[2]-o[2])<1e-5
   for a in (p['anim'].GetRotationsAttr(),p['anim'].GetTranslationsAttr(),p['anim'].GetScalesAttr()):
    assert len(a.Get(t))==len(p['joints']), (t,a.GetName())
  m.rollback(s,p);assert s.GetRootLayer().ExportToString()==before
  found=True;break
 if found:break
assert found
print('PASS skyline and casual walk, exact rollback')
