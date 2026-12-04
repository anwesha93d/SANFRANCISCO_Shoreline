"""Isolated USD test for camera-relative meter placement."""
import sys, types, runpy
from pathlib import Path
from pxr import Gf, Usd, UsdGeom

stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage,.01)
UsdGeom.Xform.Define(stage,'/World')
UsdGeom.Xform.Define(stage,'/World/Waterfront_Reference_Models')
deck=UsdGeom.Cube.Define(stage,'/World/Waterfront_Reference_Models/MOVING_overlook_deck')
deck.CreateSizeAttr(1)
deck.AddTranslateOp().Set(Gf.Vec3d(400,155,-2000))
deck.AddScaleOp().Set(Gf.Vec3f(400,40,300))
sign=UsdGeom.Xform.Define(stage,'/SeaLevelDisplay_Installed')
translate=sign.AddTranslateOp(opSuffix='displayPlacement')
translate.Set(Gf.Vec3d(-3000,155,-2000))
for t in range(0,701,100): translate.Set(Gf.Vec3d(-3000,155,-2000),t)
sign.AddRotateYOp(opSuffix='displayPlacement').Set(0)
sign.AddScaleOp(opSuffix='displaySize').Set(Gf.Vec3f(.6,.6,.6))
UsdGeom.Xform.Define(stage,'/SeaLevelDisplay_Installed/DisplaySupportMounts')
body=UsdGeom.Cube.Define(stage,'/SeaLevelDisplay_Installed/Body')
body.CreateSizeAttr(1)
body.AddTranslateOp().Set(Gf.Vec3d(0,190,0))
body.AddScaleOp().Set(Gf.Vec3f(400,300,16))
camera=Gf.Camera()
camera.horizontalAperture=36
cam_world=Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(0,200,0))
vp=types.SimpleNamespace(view=cam_world.GetInverse(),projection=camera.frustum.ComputeProjectionMatrix())
ctx=types.SimpleNamespace(get_stage=lambda:stage)
modules={name:types.ModuleType(name) for name in ['omni','omni.usd','omni.kit','omni.kit.viewport','omni.kit.viewport.utility']}
modules['omni'].usd=modules['omni.usd']
modules['omni.usd'].get_context=lambda:ctx
modules['omni.kit.viewport.utility'].get_active_viewport=lambda:vp
sys.modules.update(modules)
script=str(Path(__file__).with_name('position_meter_in_view.py'))
runpy.run_path(script,run_name='__main__')
first=translate.Get()
assert first[0]>-3000 and first[1]==155 and first[2]==-2000
assert translate.GetTimeSamples()==[float(t) for t in range(0,701,100)]
assert all((translate.Get(t)-first).GetLength()<1e-8 for t in range(0,701,100))
runpy.run_path(script,run_name='__main__')
assert (translate.Get()-first).GetLength()<1e-6, 'Repeat must not accumulate movement'
print('PASS: moved into view, all fixed keys unchanged except horizontal position, repeat is idempotent')
