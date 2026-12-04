import sys, types, runpy
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Usd, UsdGeom
stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage, 0.01)
water = UsdGeom.Cube.Define(stage, '/World/Water')
water.CreateSizeAttr(1)
pos = water.AddTranslateOp()
values = [0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]
for frame, y in zip(range(0, 701, 100), values): pos.Set(Gf.Vec3d(0, y, 0), frame)
water.AddScaleOp().Set(Gf.Vec3f(6000, .02, 5000))
camera = UsdGeom.Camera.Define(stage, '/Camera')
display = UsdGeom.Xform.Define(stage, '/SeaLevelDisplay_Installed')
display.AddTranslateOp(opSuffix='displayPlacement').Set(Gf.Vec3d(0, 50, -850))
display.AddRotateYOp(opSuffix='displayPlacement').Set(0)
class Selection:
    def set_selected_prim_paths(self, paths, expand): self.paths = paths
class Context:
    selection = Selection()
    def get_stage(self): return stage
    def get_selection(self): return self.selection
ctx = Context()
omni = types.ModuleType('omni'); usd = types.ModuleType('omni.usd')
usd.get_context = lambda: ctx; omni.usd = usd
sys.modules['omni'] = omni; sys.modules['omni.usd'] = usd
kit = types.ModuleType('omni.kit'); viewport = types.ModuleType('omni.kit.viewport'); util = types.ModuleType('omni.kit.viewport.utility')
util.get_active_viewport = lambda: types.SimpleNamespace(camera_path='/Camera')
sys.modules['omni.kit'] = kit; sys.modules['omni.kit.viewport'] = viewport; sys.modules['omni.kit.viewport.utility'] = util
runpy.run_path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\adjust_placement.py')
translate = display.GetPrim().GetAttribute('xformOp:translate:displayPlacement')
scale = display.GetPrim().GetAttribute('xformOp:scale:displaySize')
assert translate.GetTimeSamples() == list(range(0, 701, 100))
assert abs(translate.Get(700)[1] - translate.Get(0)[1] - 134.112) < .001
assert abs(translate.Get(0)[0] + 550) < 1e-8 and abs(scale.Get()[0] - .6) < 1e-6
print('ADJUSTMENT VALID:', translate.Get(0), translate.Get(700), scale.Get())
