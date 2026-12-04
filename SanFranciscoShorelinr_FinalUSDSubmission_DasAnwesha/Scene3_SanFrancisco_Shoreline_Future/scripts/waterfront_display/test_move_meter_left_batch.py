"""Test the batch meter adjustment with a small in-memory USD stage."""
import sys, types, importlib.util
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Usd, UsdGeom

spec=importlib.util.spec_from_file_location('meter_batch',str(Path(__file__).with_name('move_meter_left_batch.py')))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
stage=Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01)
sign=UsdGeom.Xform.Define(stage,'/SeaLevelDisplay_Installed')
tr=sign.AddTranslateOp(opSuffix='displayPlacement');tr.Set(Gf.Vec3d(0,100,-2000))
for t in range(0,701,100):tr.Set(Gf.Vec3d(0,100,-2000),t)
sign.AddRotateYOp(opSuffix='displayPlacement').Set(0)
sign.AddScaleOp(opSuffix='displaySize').Set(Gf.Vec3f(.6,.6,.6))
UsdGeom.Xform.Define(stage,'/SeaLevelDisplay_Installed/DisplaySupportMounts')
body=UsdGeom.Cube.Define(stage,'/SeaLevelDisplay_Installed/Body');body.CreateSizeAttr(1)
body.AddTranslateOp().Set(Gf.Vec3d(0,190,0));body.AddScaleOp().Set(Gf.Vec3f(400,300,16))
camera=Gf.Camera();camera.horizontalAperture=36
vp=types.SimpleNamespace(view=Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(0,200,0)).GetInverse(),projection=camera.frustum.ComputeProjectionMatrix())
before=stage.GetRootLayer().ExportToString()
plan=mod.preflight(stage,vp);mod.apply(stage,plan)
assert tr.Get()[0]<0 and tr.Get()[1]==100 and tr.Get()[2]==-2000
assert all((tr.Get(t)-tr.Get()).GetLength()<1e-8 for t in range(0,701,100))
try: mod.preflight(stage,vp); raise AssertionError('repeat should be blocked')
except RuntimeError: pass
mod.rollback(stage,plan)
assert stage.GetRootLayer().ExportToString()==before
plan=mod.preflight(stage,vp);plan['values'][0]=None
try:mod.apply(stage,plan);raise AssertionError('expected failure')
except (TypeError,AttributeError):pass
assert stage.GetRootLayer().ExportToString()==before
print('PASS: projection, fixed keys, once-only guard, exact rollback and injected-failure rollback')
