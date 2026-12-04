import sys, random, math
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf, Sdf
import waterfront_highlight_camera as m
random.seed(19)
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ['/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed']:
 s.Load(Sdf.Path(p))
deck=m._corners(m._bounds(s,m.DECK,0)); meter=m._corners(m._bounds(s,m.METER,0))
print('deck bounds',m._bounds(s,m.DECK,0))
print('meter bounds',m._bounds(s,m.METER,0))
target_deck=(-.26,.47,-.17,.02); target_meter=(-.70,-.33,-.26,.12)
best=[]
for k in range(14000):
 px=random.uniform(4000,12000); py=random.uniform(250,1800); pz=random.uniform(0,9000)
 tx=random.uniform(-1500,1200);ty=random.uniform(0,500);tz=random.uniform(1000,3500);f=random.uniform(15,70)
 cam=Gf.Camera();cam.horizontalAperture=36;cam.verticalAperture=25.6;cam.focalLength=f
 v=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(px,py,pz),Gf.Vec3d(tx,ty,tz),Gf.Vec3d(0,1,0)); pr=cam.frustum.ComputeProjectionMatrix()
 try: dr=m._rect(v,pr,deck);mr=m._rect(v,pr,meter)
 except RuntimeError: continue
 cost=sum((x-y)**2 for x,y in zip(dr,target_deck))+sum((x-y)**2 for x,y in zip(mr,target_meter))
 if len(best)<12 or cost<best[-1][0]:
  best.append((cost,(px,py,pz),(tx,ty,tz),f,dr,mr));best.sort();best=best[:12]
print('BEST')
for x in best[:5]: print(x)
class V: pass
vp=V();vp.camera_path=Sdf.Path('/TestCamera');p=UsdGeom.Camera.Define(s,vp.camera_path)
for rank,(_,position,target,f,dr,mr) in enumerate(best[:1]):
 c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=25.6;c.focalLength=f
 v=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(*position),Gf.Vec3d(*target),Gf.Vec3d(0,1,0));c.transform=v.GetInverse();p.SetFromCamera(c);vp.view=v;vp.projection=c.frustum.ComputeProjectionMatrix()
 try:
  dw=[m._corners(m._bounds(s,m.DECK,t)) for t in (0,1120)]; mw=[m._corners(m._bounds(s,m.METER,t)) for t in (0,1120)]
  tw=[]
  for t in (0,1120):
   bm=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(s.GetPrimAtPath(m.BRIDGE))
   tw.append([bm.Transform(Gf.Vec3d(k,0,z)) for k in (-640.,640.) for z in (65.,229.)])
  initial=[(m._rect(v,vp.projection,dw[i]),m._rect(v,vp.projection,mw[i])) for i in range(2)]
  cw=v.GetInverse();p0=cw.ExtractTranslation();fwd=cw.TransformDir(Gf.Vec3d(0,0,-1));fwd.Normalize(); cen=m._bounds(s,m.DECK,0).GetMidpoint(); depth=-(Gf.Vec4d(cen[0],cen[1],cen[2],1)*v)[2]
  old_ok=False
  for extra in (.65,.50,.40,.30,.20):
   for growth in (1.25,1.20,1.15,1.10):
    world=Gf.Matrix4d(cw);world.SetTranslateOnly(p0-fwd*(depth*extra)); nv=world.GetInverse(); np=m._projection_zoom(vp.projection,(1+extra)*growth); good=True
    for i in range(2):
     try: drect=m._rect(nv,np,dw[i]); mrect=m._rect(nv,np,mw[i]);tower=[m._project(nv,np,p) for p in tw[i]]
     except RuntimeError: good=False;break
     if not m._inside(drect,.94) or not m._inside(mrect,.94) or any(abs(x)>.96 or abs(y)>.96 for x,y in tower): good=False;break
     width=drect[1]-drect[0]; oldwidth=initial[i][0][1]-initial[i][0][0]
     ma=(mrect[1]-mrect[0])*(mrect[3]-mrect[2]);oa=(initial[i][1][1]-initial[i][1][0])*(initial[i][1][3]-initial[i][1][2])
     if width<oldwidth*1.08 or ma>oa*1.08:good=False;break
    if good:old_ok=True;break
   if old_ok:break
  plan=m.preflight(s,vp); print('MATCH',rank,'success growth',plan['growth'],'zoom',plan['zoom']); m.apply(s,plan)
  print('ORIGINAL ALGORITHM', 'success' if old_ok else 'fails')
  new=UsdGeom.Camera(s.GetPrimAtPath(m.CAMERA)).GetCamera(0);nv=new.frustum.ComputeViewMatrix();diff=max(abs(nv[i][j]-plan['world'].GetInverse()[i][j]) for i in range(4) for j in range(4));print('MATRIX ERROR',diff,'old',vp.camera_path)
  pp=new.frustum.ComputeProjectionMatrix(); mr2=m._rect(nv,pp,meter)
  bm=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(s.GetPrimAtPath(m.BRIDGE))
  print('TOWER vs METER',mr2,[m._project(nv,pp,bm.Transform(Gf.Vec3d(k,0,z))) for k in (-640.,640.) for z in (65.,229.)])
  assert s.GetRootLayer().ImportFromString(plan['before']);vp.camera_path=Sdf.Path('/TestCamera')
 except Exception as e:print('MATCH',rank,'failed:',str(e))
