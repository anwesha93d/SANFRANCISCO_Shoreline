import sys,types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom,Gf
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
source=Sdf.Layer.FindOrOpen(scene)
clone=Sdf.Layer.CreateAnonymous('walkway_test.usda');clone.TransferContent(source)
stage=Usd.Stage.Open(clone);stage.SetEditTarget(clone)
omni=types.ModuleType('omni');omni.usd=types.ModuleType('omni.usd')
omni.usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:stage)
sys.modules['omni']=omni;sys.modules['omni.usd']=omni.usd
base=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
def run(name):
 p=base+'\\'+name
 with open(p,encoding='utf8') as f:exec(compile(f.read(),p,'exec'),{'__name__':'__main__'})
deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
if not deck or not deck.GetAttribute('xformOp:translate').GetTimeSamples():
 run('install_waterfront_platform.py')
run('animate_waterfront_walkway.py')
ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
path='/World/Waterfront_Reference_Models/SEPARATE_connection_deck'
xf=UsdGeom.Xformable(stage.GetPrimAtPath(path))
m0=xf.GetLocalTransformation(Usd.TimeCode(0))
point=m0.GetInverse().Transform(Gf.Vec3d(5.8,0,1.63))
for t,expected in [(0,0),(50,.04572),(200,.18288),(700,1.34112)]:
 m=xf.GetLocalTransformation(Usd.TimeCode(t))
 rise=(m.Transform(point)-m0.Transform(point))[2]
 print('frame',t,'endpoint rise',rise,'expected',expected)
 assert abs(rise-expected)<.0001
print('WALKWAY TEST PASSED')
