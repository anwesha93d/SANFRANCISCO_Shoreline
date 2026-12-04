"""Create a separate rising-water buoyancy demonstration as a USD file.

No user stage is opened or changed. A real-time driver must separately be
started in the demonstration stage; the surface is an illustrative plane.
"""
import math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade

OUT = Path(__file__).with_name('rising_water_buoyancy_demo.usda')
RISE_CM = (0., 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112, 134.112)
FRAMES = (0, 160, 320, 480, 640, 800, 960, 1120, 1240)
RADIUS_CM = 20.0
DENSITY_KG_M3 = 550.0
MASS_KG = (4.0 * math.pi * RADIUS_CM ** 3 / 3.0) * DENSITY_KG_M3 / 1_000_000.0


def _material(stage, name, rgb, roughness):
    path = '/BuoyancyDemo/Looks/' + name
    mat = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path + '/Surface')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(roughness)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), 'surface')
    return mat


def build(path=OUT):
    path = Path(path)
    if path.exists():
        raise RuntimeError('The demo already exists; do not overwrite it: ' + str(path))
    stage = Usd.Stage.CreateNew(str(path))
    if not stage:
        raise RuntimeError('Could not create the separate demonstration stage.')
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, 0.01)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(1240)
    stage.SetTimeCodesPerSecond(60)
    stage.SetFramesPerSecond(60)
    root = UsdGeom.Xform.Define(stage, '/BuoyancyDemo')
    root.GetPrim().SetCustomDataByKey('purpose', 'Illustrative spherical buoyancy on a keyed, flat water level; not a fluid or coastal-flood model.')
    stage.SetDefaultPrim(root.GetPrim())
    scene = UsdPhysics.Scene.Define(stage, '/BuoyancyDemo/PhysicsScene')
    scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0, -1, 0))
    scene.CreateGravityMagnitudeAttr().Set(981.0)
    water = UsdGeom.Xform.Define(stage, '/BuoyancyDemo/WaterSurface')
    watert = water.AddTranslateOp()
    watert.Set(Gf.Vec3d(0, 0, 0))
    for frame, height in zip(FRAMES, RISE_CM):
        watert.Set(Gf.Vec3d(0, height, 0), frame)
    sheet = UsdGeom.Cube.Define(stage, '/BuoyancyDemo/WaterSurface/VisualPlane')
    sheet.CreateSizeAttr(1.0)
    sheet.AddTranslateOp().Set(Gf.Vec3d(0, -1, 0))
    sheet.AddScaleOp().Set(Gf.Vec3f(600, 2, 600))
    UsdShade.MaterialBindingAPI.Apply(sheet.GetPrim()).Bind(_material(stage, 'Water', (.035, .23, .40), .30))
    sphere = UsdGeom.Sphere.Define(stage, '/BuoyancyDemo/DynamicBuoy')
    sphere.CreateRadiusAttr(RADIUS_CM)
    sphere.AddTranslateOp().Set(Gf.Vec3d(0, RADIUS_CM, 0))
    UsdPhysics.RigidBodyAPI.Apply(sphere.GetPrim())
    UsdPhysics.MassAPI.Apply(sphere.GetPrim()).CreateMassAttr().Set(MASS_KG)
    UsdPhysics.CollisionAPI.Apply(sphere.GetPrim())
    UsdShade.MaterialBindingAPI.Apply(sphere.GetPrim()).Bind(_material(stage, 'Buoy', (.95, .24, .035), .45))
    sphere.GetPrim().SetCustomDataByKey('densityKgPerM3', DENSITY_KG_M3)
    sphere.GetPrim().SetCustomDataByKey('explanation', 'Buoyancy force requires the session driver; this stage is not a fluid simulation.')
    stage.GetRootLayer().Save()
    return path


if __name__ == '__main__':
    print('Created separate demonstration:', build())
