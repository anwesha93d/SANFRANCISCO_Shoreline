import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Waterfront_Pedestrian_Preview','/Waterfront_Discussion_20261126','/SeaLevelDisplay_Installed'):s.Load(p)
for path in ('/Waterfront_Discussion_20261126','/Waterfront_Pedestrian_Preview','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed'):
 root=s.GetPrimAtPath(path)
 if not root:print('MISSING',path,flush=True);continue
 for p in Usd.PrimRange(root):
  if p.GetPath().pathElementCount>root.GetPath().pathElementCount+2:continue
  name=str(p.GetPath())
  if path.endswith('Waterfront_Reference_Models') and not any(w in name.lower() for w in ('bench','overlook','rail','connection')):continue
  ops=[(str(o.GetOpName()),str(o.Get(0)),len(o.GetAttr().GetTimeSamples())) for o in UsdGeom.Xformable(p).GetOrderedXformOps()]
  try:
   b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():print('OBJECT',name,p.GetTypeName(),'range',tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()),'ops',ops,flush=True)
  except Exception:pass
for path in ('/Waterfront_Discussion_20261126/Observer_Male','/Waterfront_Discussion_20261126/Observer_Female'):
 p=s.GetPrimAtPath(path)
 if p:
  for t in (0,160,320,480,640,800,960,1120,1240):
   xf=UsdGeom.XformCache(t).GetLocalToWorldTransform(p);print('OBSERVER',path,t,tuple(round(v,1) for v in xf.ExtractTranslation()),flush=True)
for p in s.GetPrimAtPath('/Waterfront_Pedestrian_Preview').GetChildren():
 if not p.GetName().startswith('Person_'):continue
 vals=[UsdGeom.XformCache(t).GetLocalToWorldTransform(p).ExtractTranslation() for t in range(0,1241,20)]
 print('WALK',p.GetPath(),'range',*(round(f(v[i] for v in vals),1) for i in (0,2) for f in (min,max)),'samples',[(t,tuple(round(v,1) for v in (UsdGeom.XformCache(t).GetLocalToWorldTransform(p).ExtractTranslation())[::2])) for t in (0,320,640,960,1240)],flush=True)
for p in s.GetPrimAtPath('/World/Waterfront_Reference_Models').GetChildren():
 if not any(x in p.GetName().lower() for x in ('bench','light','rail_post','end_post')):continue
 b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if not b.IsEmpty() and b.GetMin()[0]<275 and b.GetMax()[0]>70 and b.GetMin()[2]<2980 and b.GetMax()[2]>2750:print('NEARPROPS',p.GetPath(),tuple(round(v,1) for v in b.GetMin()),tuple(round(v,1) for v in b.GetMax()),flush=True)
for sex,x,z,delta in (('Male',130,2850,-26),('Female',220,2925,-34)):
 p=s.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+sex);a=p.GetAttribute('xformOp:translate');v=a.Get();a.Set(type(v)(x,v[1],z));r=p.GetAttribute('xformOp:rotateY')
 for t in r.GetTimeSamples():r.Set(float(r.Get(t)+delta),t)
 for t in (0,320,640,960,1240):
  b=UsdGeom.BBoxCache(t,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange();print('CANDIDATE',sex,t,tuple(round(v,1) for v in b.GetMin()),tuple(round(v,1) for v in b.GetMax()),flush=True)
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);vp=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for path in ('/Waterfront_Discussion_20261126/Observer_Male','/Waterfront_Discussion_20261126/Observer_Female','/SeaLevelDisplay_Installed/Body','/Waterfront_Pedestrian_Preview/Person_05_female','/Waterfront_Pedestrian_Preview/Person_03_male'):
 b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(s.GetPrimAtPath(path)).ComputeAlignedRange();lo,hi=b.GetMin(),b.GetMax();a=[]
 for x in (lo[0],hi[0]):
  for y in (lo[1],hi[1]):
   for z in (lo[2],hi[2]):
    q=Gf.Vec4d(x,y,z,1)*vp
    if q[3]>0:a.append((q[0]/q[3],q[1]/q[3]))
 if a:print('SCREENBOX',path,*(round(f(p[i] for p in a),3) for i in (0,1) for f in (min,max)),flush=True)
