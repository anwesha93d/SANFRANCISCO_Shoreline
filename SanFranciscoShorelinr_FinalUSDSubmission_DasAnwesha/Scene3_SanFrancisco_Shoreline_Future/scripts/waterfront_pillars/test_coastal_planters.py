import sys,types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom
source=Sdf.Layer.FindOrOpen(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd');assert source
layer=Sdf.Layer.CreateAnonymous('plant_test.usda');layer.TransferContent(source)
s=Usd.Stage.Open(layer);s.SetEditTarget(layer)
ctx=types.SimpleNamespace(get_stage=lambda:s)
omni=types.ModuleType('omni');omni.usd=types.ModuleType('omni.usd');omni.usd.get_context=lambda:ctx
sys.modules['omni']=omni;sys.modules['omni.usd']=omni.usd
def run(path):
    with open(path,encoding='utf-8') as f:exec(compile(f.read(),path,'exec'),{'__name__':'__main__'})
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
payload=list(ref.GetMetadata('payload').GetAppliedItems())[0].assetPath
if payload.endswith('SilverSupports.usdc'):
    run(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_waterfront_platform.py')
    payload=list(ref.GetMetadata('payload').GetAppliedItems())[0].assetPath
walk=s.GetPrimAtPath('/World/Waterfront_Reference_Models/SEPARATE_connection_deck')
if not walk.GetAttribute('xformOp:transform:waterfrontWalkwayMotion'):
    run(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\animate_waterfront_walkway.py')
if payload.endswith('Telescoping.usdc'):
    run(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\install_furniture_variant.py')
run(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\install_coastal_planters.py')
for suffix in ('','_001'):
    leaf=s.GetPrimAtPath('/World/Waterfront_Reference_Models/Planter'+suffix+'/CoastalBroadLeaves_00');assert leaf
    pos=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(leaf).ExtractTranslation() for t in (0,700)]
    assert abs(pos[1][1]-pos[0][1]-134.112)<.001
for i in range(30):
    p=s.GetPrimAtPath('/World/Waterfront_Reference_Models/Plant_leaves'+('' if i==0 else '_%03d'%i))
    assert UsdGeom.Imageable(p).ComputeVisibility()==UsdGeom.Tokens.invisible
print('COASTAL_PLANTER_COMPOSITION_TEST_PASSED')
