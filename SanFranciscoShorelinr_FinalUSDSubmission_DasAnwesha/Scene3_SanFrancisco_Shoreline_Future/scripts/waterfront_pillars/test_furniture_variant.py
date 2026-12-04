import sys,types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf,Usd,UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
source=Sdf.Layer.FindOrOpen(path);assert source
layer=Sdf.Layer.CreateAnonymous('furniture_test.usda');layer.TransferContent(source)
s=Usd.Stage.Open(layer);s.SetEditTarget(layer)
ctx=types.SimpleNamespace(get_stage=lambda:s)
omni=types.ModuleType('omni');omni.usd=types.ModuleType('omni.usd');omni.usd.get_context=lambda:ctx
sys.modules['omni']=omni;sys.modules['omni.usd']=omni.usd
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
p=list(ref.GetMetadata('payload').GetAppliedItems())[0].assetPath
if p.endswith('SilverSupports.usdc'):
    install=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_waterfront_platform.py'
    with open(install,encoding='utf-8') as f: exec(compile(f.read(),install,'exec'),{'__name__':'__main__'})
walk=s.GetPrimAtPath('/World/Waterfront_Reference_Models/SEPARATE_connection_deck')
if not walk.GetAttribute('xformOp:transform:waterfrontWalkwayMotion'):
    walkway=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\animate_waterfront_walkway.py'
    with open(walkway,encoding='utf-8') as f: exec(compile(f.read(),walkway,'exec'),{'__name__':'__main__'})
paths=['SEPARATE_connection_deck','Connection_guardrail','Connection_post','Concept_hinge']
before={}
for name in paths:
    p=s.GetPrimAtPath('/World/Waterfront_Reference_Models/'+name);assert p
    xf=UsdGeom.Xformable(p)
    before[name]=(list(xf.GetXformOpOrderAttr().Get()),[xf.GetLocalTransformation(Usd.TimeCode(t)) for t in (0,200,700)])
install=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\install_furniture_variant.py'
with open(install,encoding='utf-8') as f: exec(compile(f.read(),install,'exec'),{'__name__':'__main__'})
for name in paths:
    p=s.GetPrimAtPath('/World/Waterfront_Reference_Models/'+name);assert p
    xf=UsdGeom.Xformable(p)
    assert list(xf.GetXformOpOrderAttr().Get())==before[name][0],name
    for i,t in enumerate((0,200,700)):
        assert xf.GetLocalTransformation(Usd.TimeCode(t))==before[name][1][i],(name,t)
for child in ('Planter/TreeTrunk','Planter/TreeLeafClusters_0','Bench_seat/TeakSeatSlat_00'):
    prim=s.GetPrimAtPath('/World/Waterfront_Reference_Models/'+child);assert prim
    pos=[]
    for t in (0,700): pos.append(UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(prim).ExtractTranslation())
    assert abs(pos[1][1]-pos[0][1]-134.112)<.001,(child,pos)
for i in range(30):
    suffix='' if i==0 else '_%03d'%i
    assert s.GetPrimAtPath('/World/Waterfront_Reference_Models/Plant_leaves'+suffix)
print('COMPOSED_FURNITURE_AND_WALKWAY_ANIMATION_TEST_PASSED')
