import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd, UsdGeom, Gf
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
local_asset=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\lamp_TierPathLight_source.usd'
src=Sdf.Layer.FindOrOpen(scene); layer=Sdf.Layer.CreateAnonymous('lampclone.usda'); layer.TransferContent(src)
stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone); stage.SetEditTarget(layer)
ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models'); ref.Load()
for suffix in ('','_01','_02','_03'):
    orig=stage.GetPrimAtPath('/World/__TierPathLight'+suffix)
    orig.GetPayloads().SetPayloads([Sdf.Payload(local_asset.replace('\\','/'))]); orig.Load()
deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
cache=UsdGeom.XformCache(Usd.TimeCode(0)); deck0=cache.GetLocalToWorldTransform(deck)
for index,suffix in enumerate(('','_01','_02','_03')):
    orig=stage.GetPrimAtPath('/World/__TierPathLight'+suffix)
    old0=cache.GetLocalToWorldTransform(orig)
    path=str(deck.GetPath())+'/TestAttachment_'+str(index)
    new=UsdGeom.Xform.Define(stage,path).GetPrim()
    new.GetPayloads().SetPayloads([Sdf.Payload(local_asset.replace('\\','/'))]); new.Load()
    xf=UsdGeom.Xformable(new)
    op=xf.AddTransformOp(opSuffix='testAttached')
    op.Set(old0*deck0.GetInverse())
    xf.SetXformOpOrder([op])
    b=stage.GetPrimAtPath(path+'/Body')
    assert b, 'Missing Body'
    for t in (0,200,700):
        c=UsdGeom.XformCache(Usd.TimeCode(t)); a=c.GetLocalToWorldTransform(orig); d=c.GetLocalToWorldTransform(new)
        e=max(abs(a[i][j]-d[i][j]) for i in range(4) for j in range(4))
        print(index,t,'difference',e, 'original', a.ExtractTranslation(), 'clone', d.ExtractTranslation())
        assert e < 0.0001
    print('payload/body composed and transforms matched')
print('PASS')
