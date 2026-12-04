import sys, types, runpy
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf
stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage, .01)
stage.SetTimeCodesPerSecond(60)
water = UsdGeom.Cube.Define(stage, '/World/Water')
water.CreateSizeAttr(1)
wmove = water.AddTranslateOp()
water.AddScaleOp().Set(Gf.Vec3f(10, 2, 10))
values = [0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]
for i, v in enumerate(values): wmove.Set(Gf.Vec3d(0, v, 0), i*100)
camera=UsdGeom.Camera.Define(stage, '/Cam')
display = UsdGeom.Xform.Define(stage, '/SeaLevelDisplay_Installed')
display.GetPrim().GetReferences().AddReference(r'C:/Users/anwes/OneDrive/Documents/ChatGPT/NVIDIAOmniverse/waterfront_display/Sea_Level_2030_2100_Display.usdc')
move=display.AddTranslateOp(opSuffix='displayPlacement'); move.Set(Gf.Vec3d(500, 0, 100))
for i,v in enumerate(values): move.Set(Gf.Vec3d(500, v + 1, 100), i*100)
display.AddRotateYOp(opSuffix='displayPlacement').Set(0)
display.AddScaleOp(opSuffix='displaySize').Set(Gf.Vec3f(.6,.6,.6))
class Select:
    def set_selected_prim_paths(self, paths, expand): self.paths = paths
class Context:
    selection=Select()
    def get_stage(self): return stage
    def get_selection(self): return self.selection
ctx=Context()
omni=types.ModuleType('omni'); usd=types.ModuleType('omni.usd')
kit=types.ModuleType('omni.kit'); vp=types.ModuleType('omni.kit.viewport'); util=types.ModuleType('omni.kit.viewport.utility')
usd.get_context=lambda:ctx
omni.usd=usd
util.get_active_viewport=lambda:types.SimpleNamespace(camera_path='/Cam')
for name, mod in [('omni',omni),('omni.usd',usd),('omni.kit',kit),('omni.kit.viewport',vp),('omni.kit.viewport.utility',util)]: sys.modules[name]=mod
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\install_graph_and_mounts.py'
runpy.run_path(path)
values_after=[move.Get(i*100) for i in range(8)]
assert all(v == values_after[0] for v in values_after)
assert abs(values_after[0][0] - (500-680)) < .001
assert abs(values_after[0][1] - (134.112+1+20)) < .001
assert stage.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts/Left')
assert stage.GetPrimAtPath('/SeaLevelDisplay_Installed/ProjectionGraph/Current')
assert stage.GetPrimAtPath('/SeaLevelDisplay_Installed/GaugeRise').GetAttribute('xformOp:scale').GetTimeSamples() == list(range(0,701,100))
try:
    runpy.run_path(path)
    raise AssertionError('Duplicate run was not blocked')
except RuntimeError as e:
    assert 'reference differs' in str(e)
print('VALID: combined update, fixed placement, steel supports, graph and gauge, duplicate-run protection')
