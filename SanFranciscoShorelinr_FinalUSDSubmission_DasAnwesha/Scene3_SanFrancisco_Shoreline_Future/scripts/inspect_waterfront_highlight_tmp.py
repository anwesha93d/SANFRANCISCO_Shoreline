import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, UsdShade, Sdf
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(src,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
for p in ref.GetChildren():
    if p.GetName() in ['Overlook_stone_paving','MOVING_overlook_deck','SEPARATE_connection_deck','FIXED_curved_promenade']:
        print('\n',p.GetPath(),p.GetTypeName())
        bb=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
        if not bb.IsEmpty(): print('bounds',list(bb.GetMin()),list(bb.GetMax()))
        for q in Usd.PrimRange(p):
            if q.IsA(UsdGeom.Mesh):
                m,_=UsdShade.MaterialBindingAPI(q).ComputeBoundMaterial()
                print('mesh',q.GetPath(),'mat',m.GetPath() if m else None)
                break
for path in ['/World/Waterfront_Reference_Models/_materials/Warm_limestone','/World/Waterfront_Reference_Models/_materials/Brushed_stainless_steel']:
    m=s.GetPrimAtPath(path)
    print('\nMATERIAL',path)
    for q in Usd.PrimRange(m):
        for a in q.GetAttributes():
            if a.GetName().startswith('inputs:'): print(a.GetName(),a.Get(),a.GetConnections())
