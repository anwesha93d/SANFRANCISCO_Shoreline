import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift','/SanFrancisco_City_Backdrop','/World/Waterfront_Reference_Models'):s.Load(p)
roots=('/World/Golden_Gate_Bridge_Connected','/Concept_GoldenGate_LeverLift','/World/Water','/Waterfront_Full_View_Camera_20261123')
for path in roots:
 root=s.GetPrimAtPath(path)
 if not root:print('MISSING',path,flush=True);continue
 for p in Usd.PrimRange(root):
  if p.GetPath().pathElementCount>root.GetPath().pathElementCount+2:continue
  b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty():print('PRIM',p.GetPath(),p.GetTypeName(),'bounds',tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()),'vis',UsdGeom.Imageable(p).ComputeVisibility(0),flush=True)
  if p==root:print('OPS',path,[(str(o.GetOpName()),str(o.Get(0)),o.GetAttr().GetTimeSamples()[:4]) for o in UsdGeom.Xformable(p).GetOrderedXformOps()],flush=True)
print('DONE',flush=True)
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);vp=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for z in (589,1000,1800,1914,3000,5114,6000,6439):
 v=Gf.Vec4d(-2312.9,166.7,z,1)*vp;print('PROJECT',z,round(v[0]/v[3],3),round(v[1]/v[3],3),round(v[3],3),flush=True)
for path in ('/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/Distant_Shore_Natural_Finish_20261123'):
 p=s.GetPrimAtPath(path)
 if p:
  b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty():print('COAST',path,tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()),flush=True)
