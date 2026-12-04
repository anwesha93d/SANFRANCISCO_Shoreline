"""Run once in the open scene's USD Composer Script Editor.

Adds a separate, movable display. The asset remains in the workspace and
must accompany the project if it is moved to another machine.
"""
import math
from pathlib import Path
import omni.usd
from pxr import Gf, Usd, UsdGeom

ASSET = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\Sea_Level_2030_2100_Display.usdc')
DISPLAY_PATH = '/SeaLevelDisplay_Installed'
stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront stage before installing the display.')
if not ASSET.is_file():
    raise RuntimeError('Display asset not found: ' + str(ASSET))
if stage.GetPrimAtPath(DISPLAY_PATH).IsValid():
    raise RuntimeError('Display already exists at ' + DISPLAY_PATH + '; select and adjust it instead.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y:
    raise RuntimeError('Expected a Y-up stage; no changes were made.')
if abs(UsdGeom.GetStageMetersPerUnit(stage) - 0.01) > 1e-8:
    raise RuntimeError('Expected a centimetre stage; no changes were made.')
if abs(stage.GetTimeCodesPerSecond() - 60.0) > 1e-8:
    raise RuntimeError('Expected 60 time codes per second; no changes were made.')

# Place the sign in front of the active perspective camera when accessible.
# It is a separate world-root prim so /World transforms do not affect it.
position = Gf.Vec3d(0, 0, 0)
rotation_y = 0.0
placement = 'stage origin; select the display and move it into view'
try:
    from omni.kit.viewport.utility import get_active_viewport
    viewport = get_active_viewport()
    camera_path = str(viewport.camera_path)
    camera = stage.GetPrimAtPath(camera_path)
    if not camera.IsValid():
        raise RuntimeError('Active camera is not available on the stage.')
    matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(camera)
    eye = matrix.Transform(Gf.Vec3d(0, 0, 0))
    forward = matrix.TransformDir(Gf.Vec3d(0, 0, -1))
    flat = Gf.Vec3d(forward[0], 0, forward[2])
    if flat.GetLength() < 1e-6:
        raise RuntimeError('Camera looks vertically; move the display manually.')
    flat.Normalize()
    position = eye + flat * 850.0
    position[1] = eye[1] - 150.0
    toward_eye = -flat
    rotation_y = math.degrees(math.atan2(toward_eye[0], toward_eye[2]))
    placement = 'in front of the active camera'
except Exception as error:
    print('Automatic placement unavailable:', error)

with Usd.EditContext(stage, stage.GetRootLayer()):
    display = UsdGeom.Xform.Define(stage, DISPLAY_PATH)
    if not display.GetPrim().GetReferences().AddReference(str(ASSET).replace('\\', '/')):
        raise RuntimeError('Could not add the display reference.')
    xform = UsdGeom.Xformable(display.GetPrim())
    xform.AddTranslateOp(opSuffix='displayPlacement').Set(position)
    xform.AddRotateYOp(opSuffix='displayPlacement').Set(rotation_y)

omni.usd.get_context().get_selection().set_selected_prim_paths([DISPLAY_PATH], True)
print('Display installed at', DISPLAY_PATH, placement)
print('Select it to move, rotate or scale. Save the scene after checking placement.')
print('The panel is an illustrative projection, with rise measured from 2030.')
