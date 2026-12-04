import sys, types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd, UsdGeom, UsdShade
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
fixture=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\3-TierPathLight.usd'
root=Sdf.Layer.CreateAnonymous('mount_test.usda'); root.TransferContent(Sdf.Layer.FindOrOpen(scene))
stage=Usd.Stage.Open(root,Usd.Stage.LoadNone);stage.SetEditTarget(root)
stage.GetPrimAtPath('/World/Waterfront_Reference_Models').Load()
for suffix in ('','_01','_02','_03'):
    p=stage.GetPrimAtPath('/World/__TierPathLight'+suffix)
    p.GetPayloads().SetPayloads([Sdf.Payload(fixture)])
    p.Load()
body_before={}
for suffix in ('','_01','_02','_03'):
    body=stage.GetPrimAtPath('/World/__TierPathLight'+suffix+'/Body')
    body_before[suffix]=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(body) for t in (0,200,700)]
omni=types.ModuleType('omni');omni.usd=types.ModuleType('omni.usd')
omni.usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:stage)
sys.modules['omni']=omni;sys.modules['omni.usd']=omni.usd
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\mount_deck_lamps.py'
exec(compile(open(path,encoding='utf-8').read(),path,'exec'),{'__name__':'__main__'})
for suffix in ('','_01','_02','_03'):
    old=stage.GetPrimAtPath('/World/__TierPathLight'+suffix)
    new=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck/MountedDeckLights/__TierPathLight'+suffix)
    assert not old.IsActive() and new and new.IsActive()
    p0=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(new).ExtractTranslation()
    p7=UsdGeom.XformCache(Usd.TimeCode(700)).GetLocalToWorldTransform(new).ExtractTranslation()
    assert abs(p7[1]-p0[1]-134.112)<.001
    assert new.GetAttribute('xformOpOrder').Get()==['xformOp:transform:deckMount']
    body=stage.GetPrimAtPath(str(new.GetPath())+'/Body')
    assert body
    for i,t in enumerate((0,200,700)):
        mat=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(body)
        assert all(abs(mat[r][c]-body_before[suffix][i][r][c])<.001 for r in range(4) for c in range(4))
    material=UsdShade.MaterialBindingAPI(body).ComputeBoundMaterial()[0]
    assert material and str(new.GetPath()) in str(material.GetPath()), str(material.GetPath())
print('PASS: four mounted fixtures follow the deck without double animation')
