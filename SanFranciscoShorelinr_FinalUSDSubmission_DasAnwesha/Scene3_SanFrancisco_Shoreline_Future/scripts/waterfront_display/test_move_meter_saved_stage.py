"""Check guarded meter movement on a separate process' unsaved stage."""
import sys, types, importlib.util
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom
spec=importlib.util.spec_from_file_location('meter_batch',str(Path(__file__).with_name('move_meter_left_batch.py')))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
file=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
source=Sdf.Layer.FindOrOpen(file)
copy=Sdf.Layer.CreateAnonymous('test.usda');copy.TransferContent(source)
stage=Usd.Stage.Open(copy,load=Usd.Stage.LoadNone)
stage.Load('/SeaLevelDisplay_Installed')
sign=stage.GetPrimAtPath('/SeaLevelDisplay_Installed');body=stage.GetPrimAtPath('/SeaLevelDisplay_Installed/Body')
matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(body)
center=matrix.Transform(Gf.Vec3d(0,0,0))
angle=float(sign.GetAttribute('xformOp:rotateY:displayPlacement').Get())
rot=Gf.Rotation(Gf.Vec3d(0,1,0),angle)
eye=center+rot.TransformDir(Gf.Vec3d(0,0,2200))
camworld=Gf.Matrix4d(1).SetRotate(rot);camworld.SetTranslateOnly(eye)
cam=Gf.Camera();cam.horizontalAperture=36
viewport=types.SimpleNamespace(view=camworld.GetInverse(),projection=cam.frustum.ComputeProjectionMatrix())
tr=sign.GetAttribute('xformOp:translate:displayPlacement')
before=copy.ExportToString();v=tr.Get();samples=tr.GetTimeSamples()
plan=mod.preflight(stage,viewport);mod.apply(stage,plan)
assert tr.Get()[1]==v[1] and tr.GetTimeSamples()==samples
mod.rollback(stage,plan)
assert copy.ExportToString()==before
print('PASS saved scene meter: keys preserved; camera-left adjustment and rollback; no save')
