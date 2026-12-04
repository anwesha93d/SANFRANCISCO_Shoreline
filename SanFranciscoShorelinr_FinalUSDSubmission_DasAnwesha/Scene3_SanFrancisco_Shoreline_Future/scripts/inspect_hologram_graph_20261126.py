import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom
import future_research_lab_open_scene_20261126 as prior
import research_lab_holograms_connector_20261126 as second
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(prior.LAB):prior.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
cam=UsdGeom.Camera(s.GetPrimAtPath(second.CAM)).GetCamera(0);vp=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix();cache=UsdGeom.XformCache(0)
for path in (prior.LAB.AppendChild('ProjectionCurve'),prior.LAB.AppendChild('EndYear'),second.HOLO.AppendPath('Globe/Grid')):
 p=s.GetPrimAtPath(path);xf=cache.GetLocalToWorldTransform(p);points=UsdGeom.BasisCurves(p).GetPointsAttr().Get(0);screen=[]
 for pt in points:
  world=xf.Transform(Gf.Vec3d(*pt));q=Gf.Vec4d(*world,1)*vp;screen.append((q[0]/q[3],q[1]/q[3]))
 print('PROJ',p.GetPath(),min(x for x,y in screen),max(x for x,y in screen),min(y for x,y in screen),max(y for x,y in screen),flush=True)
print('DONE')
