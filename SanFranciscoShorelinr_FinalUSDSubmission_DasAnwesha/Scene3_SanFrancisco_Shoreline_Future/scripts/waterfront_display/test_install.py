import sys, types, runpy
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
stage=Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage,.01)
stage.SetTimeCodesPerSecond(60)
class Selection:
    def set_selected_prim_paths(self, paths, expand): self.paths=paths
class Context:
    selection=Selection()
    def get_stage(self): return stage
    def get_selection(self): return self.selection
ctx=Context()
omni=types.ModuleType('omni'); usd=types.ModuleType('omni.usd')
usd.get_context=lambda:ctx
omni.usd=usd
sys.modules['omni']=omni; sys.modules['omni.usd']=usd
runpy.run_path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\install_in_composer.py')
p=stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
assert p and stage.GetPrimAtPath('/SeaLevelDisplay_Installed/GaugeRise')
assert stage.GetPrimAtPath('/SeaLevelDisplay_Installed/GaugeRise').GetAttribute('xformOp:scale').GetTimeSamples() == [0,100,200,300,400,500,600,700]
assert ctx.selection.paths == ['/SeaLevelDisplay_Installed']
print('INSTALL VALID: display referenced and selected; stage samples preserved.')
