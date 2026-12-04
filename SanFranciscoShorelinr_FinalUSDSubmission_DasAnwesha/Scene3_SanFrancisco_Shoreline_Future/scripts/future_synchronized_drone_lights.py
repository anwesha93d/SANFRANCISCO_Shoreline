"""Synchronize only the amber indicator lights on both future-scene drones.

Run in the open future stage from the Composer Script Editor, with playback
paused. Repeatable. Does not save, change the timeline, or alter flight paths.
The bright lenses use static emissive materials and animated visibility instead
of animated material colors, which some real-time renderers fail to update.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

DRONES = (
    ('/Future_Aerial_And_Manta_20261128/Survey_Drone', 'ForwardSensor'),
    ('/Future_Visible_Manta_Research_Robot_20261128/Craft', 'Sensor_Optic'),
)
LOOKS = '/Future_Synchronized_Drone_Indicator_Looks_20261129'
FLASH_NAME = 'SynchronizedAmberFlash_20261129'


def make_material(stage, name, color, emission):
    material = UsdShade.Material.Define(stage, LOOKS + '/' + name)
    shader = UsdShade.Shader.Define(stage, LOOKS + '/' + name + '/Surface')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('emissiveColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(0.3)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
    return material


def apply(stage):
    if not stage:
        raise RuntimeError('Open the future waterfront scene first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer before running the script.')
    start, end, fps = float(stage.GetStartTimeCode()), float(stage.GetEndTimeCode()), float(stage.GetTimeCodesPerSecond())
    if fps <= 0 or end <= start:
        raise RuntimeError('The stage needs a valid animation range and time rate.')
    lenses = []
    for drone, front in DRONES:
        for name in ['Blinking_Sensors_20261129/Lens_%d' % i for i in range(4)] + [front]:
            path = drone + '/' + name
            prim = stage.GetPrimAtPath(path)
            if not prim or not prim.IsA(UsdGeom.Sphere) or prim.IsInstanceProxy():
                raise RuntimeError('Expected an editable spherical drone indicator: ' + path)
            radius = UsdGeom.Sphere(prim).GetRadiusAttr().Get()
            if radius is None or radius <= 0:
                raise RuntimeError('Indicator has an invalid radius: ' + path)
            lenses.append((path, float(radius)))

    # Preserve the complete unsaved root-layer state in case a USD edit fails.
    before = layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage, LOOKS)
        dim = make_material(stage, 'AmberLensDim', (.18, .045, .006), (.035, .009, .001))
        bright = make_material(stage, 'AmberLensLit', (1.0, .47, .055), (3.5, 1.12, .07))
        period = .85 * fps
        on_time = .27 * fps
        for path, radius in lenses:
            original = stage.GetPrimAtPath(path)
            UsdShade.MaterialBindingAPI.Apply(original).Bind(dim)
            flash_path = path + '/' + FLASH_NAME
            if stage.GetPrimAtPath(flash_path):
                stage.RemovePrim(flash_path)
            flash = UsdGeom.Sphere.Define(stage, flash_path)
            flash.CreateRadiusAttr(radius * 1.04)
            UsdShade.MaterialBindingAPI.Apply(flash.GetPrim()).Bind(bright, UsdShade.Tokens.strongerThanDescendants)
            visibility = flash.CreateVisibilityAttr()
            visibility.Set(UsdGeom.Tokens.inherited)
            n = 0
            while start + n * period <= end:
                on = start + n * period
                visibility.Set(UsdGeom.Tokens.inherited, Usd.TimeCode(on))
                if on + on_time <= end:
                    visibility.Set(UsdGeom.Tokens.invisible, Usd.TimeCode(on + on_time))
                n += 1
        print('Both drone indicator sets now blink amber together: %d indicators.' % len(lenses))
        print('Play the timeline to preview. The scene has not been saved.')
    except Exception:
        layer.ImportFromString(before)
        raise


if __name__ == '__main__':
    import omni.usd
    apply(omni.usd.get_context().get_stage())
