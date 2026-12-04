import sys, math, random
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf, Sdf
import waterfront_highlight_camera as m
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed'): stage.Load(p)
class View: pass
vp=View();vp.camera_path=Sdf.Path('/TestCamera');camera=UsdGeom.Camera.Define(stage,vp.camera_path)
c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=25.8
sign=m._corners(m._bounds(stage,m.METER,0));deck=m._corners(m._bounds(stage,m.DECK,0))
refsign=(-.70,-.33,-.26,.12);refdeck=(-.26,.51,-.18,.01)
random.seed(17);best=[]
for _ in range(22000):
 px=random.uniform(3500,14000); pz=random.uniform(500,8000); py=random.uniform(220,1700)
 tz=random.uniform(1300,4000);ty=random.uniform(100,850); focal=random.uniform(20,70)
 view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(px,py,pz),Gf.Vec3d(0,ty,tz),Gf.Vec3d(0,1,0));c.focalLength=focal;proj=c.frustum.ComputeProjectionMatrix()
 try: a=m._rect(view,proj,sign);b=m._rect(view,proj,deck)
 except RuntimeError: continue
 err=sum((a[i]-refsign[i])**2 for i in range(4))+sum((b[i]-refdeck[i])**2 for i in range(4))
 best.append((err,px,py,pz,ty,tz,focal,view,proj))
best.sort(key=lambda x:x[0]); print('BEST',[(round(q[0],4),*[round(v,1) for v in q[1:7]]) for q in best[:3]])
for err,px,py,pz,ty,tz,focal,view,proj in best[:3]:
 c.focalLength=focal;c.transform=view.GetInverse();camera.SetFromCamera(c);vp.view=view;vp.projection=proj
 try:
  plan=m.preflight(stage,vp);print('PASS screenshot-like',round(err,4),'growth',round(plan['growth'],3),'zoom',round(plan['zoom'],3));break
 except RuntimeError as e: print('FAIL screenshot-like',round(err,4),str(e))
