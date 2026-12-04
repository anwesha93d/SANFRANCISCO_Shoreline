"""Adjust the existing display in the current camera view; run just once.

The display becomes stationary on two long supports, not a floating body.
The supports extend below the modelled 2030 water surface; no seabed contact
is asserted. It does not touch the display's data animation or asset reference.
"""
import omni.usd
from omni.kit.viewport.utility import get_active_viewport
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
    raise RuntimeError('Expected a Y-up stage in centimeters; no changes made.')
display = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
water = stage.GetPrimAtPath('/World/Water')
if not display or not water:
    raise RuntimeError('Display or water not found; no changes made.')
if stage.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts'):
    raise RuntimeError('This adjustment already ran; no changes made.')
ops = UsdGeom.Xformable(display).GetOrderedXformOps()
expected = ['xformOp:translate:displayPlacement', 'xformOp:rotateY:displayPlacement', 'xformOp:scale:displaySize']
if [str(op.GetOpName()) for op in ops] != expected:
    raise RuntimeError('Unexpected display transform; no changes made.')
translate = ops[0].GetAttr()
scale = ops[2].GetAttr().Get()
if not scale or any(abs(float(s) - .6) > .001 for s in scale):
    raise RuntimeError('Unexpected display scale; no changes made.')
stack = translate.GetPropertyStack()
if not stack or stack[0].layer != stage.GetRootLayer():
    raise RuntimeError('A stronger layer controls display placement; no changes made.')
water_move = water.GetAttribute('xformOp:translate')
times = list(water_move.GetTimeSamples()) if water_move else []
if len(times) != 8 or abs(times[0]) > 1e-6 or abs(times[-1]-700) > 1e-6:
    raise RuntimeError('Expected eight active water keys from frame 0 to 700; no changes made.')
if list(translate.GetTimeSamples()) != times:
    raise RuntimeError('Unexpected display position keys; no changes made.')
heights = []
for t in times:
    cache = UsdGeom.BBoxCache(Usd.TimeCode(t), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    bounds = cache.ComputeWorldBound(water).ComputeAlignedRange()
    if bounds.IsEmpty():
        raise RuntimeError('Water bounds are unavailable; no changes made.')
    heights.append(bounds.GetMax()[1])
if abs(heights[-1] - heights[0] - 134.112) > .1:
    raise RuntimeError('Water rise differs from the expected animation; no changes made.')
viewport = get_active_viewport()
camera = stage.GetPrimAtPath(str(viewport.camera_path)) if viewport else None
if not camera:
    raise RuntimeError('Active camera unavailable; no changes made.')
matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(camera)
right = matrix.TransformDir(Gf.Vec3d(1, 0, 0))
right[1] = 0
if right.GetLength() < 1e-6:
    raise RuntimeError('Cannot determine camera-left; no changes made.')
right.Normalize()
current = Gf.Vec3d(translate.Get(Usd.TimeCode(700)))
position = current - right * 680.0
# Keep the panel safely above the 2100 modelled surface; 20 cm is visual clearance.
position[1] = heights[-1] + 20.0
# Two piles run from just inside the feet down to 2 m below the 2030 surface.
# They are illustrative and are not tested against bathymetry or seafloor.
scale_factor = .6
lower_local = ((heights[0] - 200.0) - position[1]) / scale_factor
upper_local = 8.0
height_local = upper_local - lower_local
centre_local = (upper_local + lower_local) / 2.0

with Usd.EditContext(stage, stage.GetRootLayer()):
    translate.Set(position)
    for t in times:
        translate.Set(position, Usd.TimeCode(t))
    support = UsdGeom.Scope.Define(stage, '/SeaLevelDisplay_Installed/DisplaySupportMounts')
    material = UsdShade.Material.Define(stage, support.GetPath().AppendChild('Steel'))
    shader = UsdShade.Shader.Define(stage, material.GetPath().AppendChild('Preview'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.37, .47, .52))
    shader.CreateInput('metallic', Sdf.ValueTypeNames.Float).Set(.7)
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(.3)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
    for name, x in [('Left', -155.0), ('Right', 105.0)]:
        pile = UsdGeom.Cylinder.Define(stage, support.GetPath().AppendChild(name))
        pile.CreateAxisAttr(UsdGeom.Tokens.y)
        pile.CreateRadiusAttr(15.0)
        pile.CreateHeightAttr(height_local)
        pile.AddTranslateOp().Set(Gf.Vec3d(x, centre_local, 0))
        UsdShade.MaterialBindingAPI.Apply(pile.GetPrim()).Bind(material)

omni.usd.get_context().get_selection().set_selected_prim_paths(['/SeaLevelDisplay_Installed'], True)
print('Display moved farther left and fixed above 2100 water height.')
print('Two steel supports extend below 2030 water; seabed contact is not modelled.')
print('Check framing and clearance from another angle at frames 0 and 700 before saving.')
