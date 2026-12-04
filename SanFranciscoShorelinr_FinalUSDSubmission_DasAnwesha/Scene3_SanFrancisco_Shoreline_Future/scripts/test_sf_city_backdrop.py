import sys,types,runpy
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
original=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.CreateInMemory()
stage.GetRootLayer().subLayerPaths.append(original)
UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01)
stage.SetTimeCodesPerSecond(60)
camera=UsdGeom.Camera.Define(stage,'/TestCamera')
camera.AddTranslateOp().Set(Gf.Vec3d(-2300,300,9000))
bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected'); bridge.Load()
before=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(bridge)
water_samples=stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate').GetTimeSamples()
class Selection:
    def set_selected_prim_paths(self,paths,expand): self.paths=paths
class Context:
    selection=Selection()
    def get_stage(self):return stage
    def get_selection(self):return self.selection
ctx=Context()
omni=types.ModuleType('omni');usd=types.ModuleType('omni.usd');usd.get_context=lambda:ctx;omni.usd=usd
kit=types.ModuleType('omni.kit');viewport=types.ModuleType('omni.kit.viewport');utility=types.ModuleType('omni.kit.viewport.utility')
utility.get_active_viewport=lambda:types.SimpleNamespace(camera_path='/TestCamera')
for n,m in [('omni',omni),('omni.usd',usd),('omni.kit',kit),('omni.kit.viewport',viewport),('omni.kit.viewport.utility',utility)]:sys.modules[n]=m
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_sf_city_backdrop.py'
runpy.run_path(p)
assert stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/CityAsset/Meshes')
assert UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(bridge)==before
assert ctx.selection.paths==['/SanFrancisco_City_Backdrop']
assert stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate').GetTimeSamples()==water_samples
try: runpy.run_path(p)
except RuntimeError as e: assert 'already exists' in str(e)
else: raise AssertionError('Repeat guard missing')
print('VERIFIED: separate city reference, bridge preserved, water keys preserved, duplicate guard.')
