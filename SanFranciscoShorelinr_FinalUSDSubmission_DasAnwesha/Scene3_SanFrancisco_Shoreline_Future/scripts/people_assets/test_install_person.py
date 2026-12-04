import sys, types, runpy
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
stage=Usd.Stage.CreateInMemory(); stage.SetTimeCodesPerSecond(60); UsdGeom.SetStageUpAxis(stage,'Y');UsdGeom.SetStageMetersPerUnit(stage,.01)
floor=UsdGeom.Cube.Define(stage,'/World/Waterfront_Reference_Models/FIXED_curved_promenade');floor.CreateSizeAttr(1);floor.AddTranslateOp().Set(Gf.Vec3d(0,152,1350));floor.AddScaleOp().Set(Gf.Vec3f(2700,1,500))
class Selection:
 def set_selected_prim_paths(self,*args): pass
class Context:
 def get_stage(self): return stage
 def get_selection(self): return Selection()
omni=types.ModuleType('omni'); usd=types.ModuleType('omni.usd');usd.get_context=lambda:Context();omni.usd=usd;sys.modules['omni']=omni;sys.modules['omni.usd']=usd
runpy.run_path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\install_test_person.py')
p=stage.GetPrimAtPath('/Person_Promenade_Test/Character/party_m_0001/ManRoot/Party_M_0001/Party_M_0001/Party_M_0001/Animation')
a=p.GetAttribute('rotations');times=a.GetTimeSamples();print('ROTATIONS range:',times[0],times[-1], 'count:',len(times)); assert abs(times[-1]-511)<.01
assert a.Get(0)!=a.Get(120)
assert stage.GetPrimAtPath('/Person_Promenade_Test').GetAttribute('xformOp:translate').Get()==Gf.Vec3d(650,152.6,1350)
print('PASS: scene reference, placement, skeleton and sampled animation.')
