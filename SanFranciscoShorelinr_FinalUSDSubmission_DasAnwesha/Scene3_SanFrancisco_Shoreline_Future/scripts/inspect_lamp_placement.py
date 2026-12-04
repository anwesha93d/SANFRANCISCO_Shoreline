import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(scene, Usd.Stage.LoadNone)
world=stage.GetPrimAtPath('/World')
print('ROOT CHILDREN',[(str(p.GetPath()),p.GetTypeName()) for p in stage.GetPseudoRoot().GetChildren()])
for p in stage.TraverseAll():
    if any(s in p.GetName().lower() for s in ['light','lamp','lantern','bollard']):
        print('ANY MATCH',p.GetPath(),p.GetTypeName(),p.IsActive(),p.IsLoaded())
print('WORLD direct children:')
for p in world.GetAllChildren():
    nm=p.GetName()
    if any(s in nm.lower() for s in ['light','lamp','lantern','post','pole','bollard']):
        print('CANDIDATE',p.GetPath(),p.GetTypeName(),'payload',p.GetMetadata('payload'),'ref',p.GetMetadata('references'))
        try:
            p.Load()
            b=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(p).ComputeAlignedRange()
            print('  BOUNDS',b.GetMin(),b.GetMax(),'children',[(x.GetName(),x.GetTypeName()) for x in p.GetChildren()][:12])
            print('  TRANSFORMS',[(str(a.GetName()),str(a.Get()),a.GetTimeSamples()) for a in p.GetAttributes() if a.GetName().startswith('xformOp:')])
        except Exception as e: print('ERROR',repr(e))
ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
if ref:
    ref.Load()
    for p in Usd.PrimRange(ref):
        if any(s in p.GetName().lower() for s in ['light','lamp','lantern','bollard']):
            print('IN REF',p.GetPath(),p.GetTypeName())
    deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    if deck:
        b=UsdGeom.BBoxCache(0,[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(deck).ComputeAlignedRange()
        print('DECK BOUNDS',b.GetMin(),b.GetMax())
