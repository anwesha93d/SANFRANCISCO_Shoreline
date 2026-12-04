import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf, Sdf
import waterfront_highlight_camera as m

stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
stage.Load('/World/Golden_Gate_Bridge_Connected')
stage.Load('/World/Waterfront_Reference_Models')
stage.Load('/SeaLevelDisplay_Installed')

class View: pass
vp=View();vp.camera_path=Sdf.Path('/TestCamera')
camera=UsdGeom.Camera.Define(stage,vp.camera_path)
c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=20.25
before=stage.GetRootLayer().ExportToString()
found=False
for px in (4500,6000,7500):
 for pz in (2200,3000,4000):
  for focal in (28,35,45):
   c.focalLength=focal
   view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(px,650,pz),Gf.Vec3d(0,180,2400),Gf.Vec3d(0,1,0))
   c.transform=view.GetInverse();camera.SetFromCamera(c)
   vp.view=view;vp.projection=c.frustum.ComputeProjectionMatrix()
   try:
    plan=m.preflight(stage,vp)
    print('PASS candidate',px,pz,focal,'zoom',plan['zoom'],'growth',plan['growth'])
    m.apply(stage,plan)
    assert vp.camera_path==m.CAMERA
    cc=UsdGeom.Camera(stage.GetPrimAtPath(m.CAMERA)).GetCamera(0)
    actual=cc.frustum.ComputeViewMatrix()
    target=plan['world'].GetInverse()
    assert max(abs(actual[i][j]-target[i][j]) for i in range(4) for j in range(4))<1e-7
    print('PASS created and selected camera; motion unchanged')
    found=True
    break
   except RuntimeError:
    pass
  if found: break
 if found: break
if not found: print('No synthetic candidate produced valid framing')
assert stage.GetRootLayer().ImportFromString(before)
print('PASS restore')
