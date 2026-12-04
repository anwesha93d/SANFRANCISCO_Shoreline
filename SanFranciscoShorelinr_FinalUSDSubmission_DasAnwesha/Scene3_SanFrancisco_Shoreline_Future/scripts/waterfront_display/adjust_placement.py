"""Move the already-installed sea-level display to open water, once.

Run in the Composer Script Editor with the intended camera view active.
The display follows the water's existing world-space height samples.
"""
import omni.usd
from pxr import Gf, Usd, UsdGeom
from omni.kit.viewport.utility import get_active_viewport

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError("Open the waterfront stage first.")
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - 0.01) > 1e-8:
    raise RuntimeError("Expected a Y-up stage in centimeters; no changes made.")
display = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
water = stage.GetPrimAtPath('/World/Water')
if not display or not water:
    raise RuntimeError("The installed display or water was not found; no changes made.")
xform = UsdGeom.Xformable(display)
ops = xform.GetOrderedXformOps()
names = [str(op.GetOpName()) for op in ops]
expected = ['xformOp:translate:displayPlacement', 'xformOp:rotateY:displayPlacement']
if names != expected:
    raise RuntimeError("The display transform has changed or this adjustment already ran. No changes made: " + str(names))
translate = ops[0].GetAttr()
if translate.GetTimeSamples():
    raise RuntimeError("The display already has position animation. No changes made.")
water_translate = water.GetAttribute('xformOp:translate')
times = water_translate.GetTimeSamples() if water_translate else []
if len(times) != 8 or abs(times[0]) > 1e-6 or abs(times[-1] - 700) > 1e-6:
    raise RuntimeError("Expected the eight active water keys from frame 0 to 700. No changes made.")
viewport = get_active_viewport()
camera = stage.GetPrimAtPath(str(viewport.camera_path))
if not camera:
    raise RuntimeError("The active camera is not available. No changes made.")
camera_matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(camera)
right = camera_matrix.TransformDir(Gf.Vec3d(1, 0, 0))
right[1] = 0
if right.GetLength() < 1e-6:
    raise RuntimeError("Could not determine camera left. No changes made.")
right.Normalize()
position = Gf.Vec3d(translate.Get()) - right * 550.0

# Measure the water's top in world coordinates, so /World transforms are respected.
heights = []
for t in times:
    cache = UsdGeom.BBoxCache(Usd.TimeCode(t), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    bounds = cache.ComputeWorldBound(water).ComputeAlignedRange()
    if bounds.IsEmpty():
        raise RuntimeError("Water has no measurable bounds. No changes made.")
    heights.append(bounds.GetMax()[1])
if abs((heights[-1] - heights[0]) - 134.112) > 0.1:
    raise RuntimeError("Water height does not match the expected rise. No changes made.")

with Usd.EditContext(stage, stage.GetRootLayer()):
    # 0.6 gives a panel approximately 2.4 m wide and 2 m high.
    xform.AddScaleOp(opSuffix='displaySize').Set(Gf.Vec3f(0.6, 0.6, 0.6))
    for t, height in zip(times, heights):
        translate.Set(Gf.Vec3d(position[0], height, position[2]), Usd.TimeCode(t))

omni.usd.get_context().get_selection().set_selected_prim_paths(['/SeaLevelDisplay_Installed'], True)
print('Display moved to camera-left and scaled to 60%.')
print('Its base follows water height at frames:', times)
print('Check its placement and clearance in the viewport before saving.')
