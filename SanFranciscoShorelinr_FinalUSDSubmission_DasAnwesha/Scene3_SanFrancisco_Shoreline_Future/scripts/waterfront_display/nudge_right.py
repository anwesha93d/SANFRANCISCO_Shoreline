"""Move the installed sign 1.2 m camera-right without changing its animation."""
import omni.usd
from omni.kit.viewport.utility import get_active_viewport
from pxr import Gf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - 0.01) > 1e-8:
    raise RuntimeError('Expected a Y-up stage in centimeters; no changes made.')
display = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
if not display or not stage.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts'):
    raise RuntimeError('The fixed display and supports were not found; no changes made.')
translate = display.GetAttribute('xformOp:translate:displayPlacement')
if not translate:
    raise RuntimeError('Display placement was not found; no changes made.')
stack = translate.GetPropertyStack()
if not stack or stack[0].layer != stage.GetRootLayer():
    raise RuntimeError('A stronger layer controls the display position; no changes made.')
times = list(translate.GetTimeSamples())
if times != [0.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 700.0]:
    raise RuntimeError('Unexpected display position samples; no changes made.')
default = translate.Get(Usd.TimeCode.Default())
values = [(t, translate.Get(Usd.TimeCode(t))) for t in times]
if default is None or any(value is None for _, value in values):
    raise RuntimeError('Could not read display position; no changes made.')
viewport = get_active_viewport()
camera = stage.GetPrimAtPath(str(viewport.camera_path)) if viewport else None
if not camera:
    raise RuntimeError('Active camera unavailable; no changes made.')
matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(camera)
right = matrix.TransformDir(Gf.Vec3d(1, 0, 0))
right[1] = 0.0
if right.GetLength() < 1e-6:
    raise RuntimeError('Cannot determine camera-right; no changes made.')
right.Normalize()
offset = right * 120.0
with Usd.EditContext(stage, stage.GetRootLayer()):
    translate.Set(Gf.Vec3d(default) + offset)
    for t, value in values:
        translate.Set(Gf.Vec3d(value) + offset, Usd.TimeCode(t))
print('Display and supports moved 1.2 m camera-right at all frames.')
print('Check the view and save if the position looks right.')
