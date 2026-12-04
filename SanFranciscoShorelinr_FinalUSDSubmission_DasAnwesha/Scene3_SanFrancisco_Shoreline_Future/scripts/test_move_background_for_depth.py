import os,sys
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf,Sdf
import move_background_for_depth as m
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(src,Usd.Stage.LoadNone)
for p in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/World/FREE_Sandy_Rock_Hill','/SanFrancisco_City_Backdrop'):
    stage.Load(Sdf.Path(p))
class View: pass
vp=View();vp.camera_path='/Synthetic'
camera=Gf.Camera();camera.horizontalAperture=36;camera.verticalAperture=20.25;camera.focalLength=35
root=stage.GetRootLayer();before=root.ExportToString();found=False
for z in (1800,2500,3500,4500,6000):
    for x in (4000,6000,9000):
        view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(x,600,z),Gf.Vec3d(-1000,160,2400),Gf.Vec3d(0,1,0))
        camera.transform=view.GetInverse();vp.view=view;vp.projection=camera.frustum.ComputeProjectionMatrix()
        try:
            p=m.preflight(stage,vp)
        except RuntimeError as e:
            print('SKIP',x,z,str(e));continue
        print('FOUND',x,z,'amount',p['amount'],'shrink',p['shrink'])
        real=m._snapshot
        def fail_snapshot(stage): raise RuntimeError('injected verification failure')
        m._snapshot=fail_snapshot
        try:
            m.apply(stage,p)
            raise AssertionError('Expected injected failure')
        except RuntimeError as e:
            assert 'injected verification failure' in str(e)
        finally:
            m._snapshot=real
        assert root.ExportToString()==before,'Failure did not restore exact root layer'
        p=m.preflight(stage,vp)
        m.apply(stage,p)
        assert m._snapshot(stage)==p['snapshot']
        assert root.ImportFromString(before) and root.ExportToString()==before
        found=True;break
    if found:break
assert found,'No valid synthetic view'
print('PASS: city/land/foundations/rock move together, waterfront animation preserved, rollback exact')
