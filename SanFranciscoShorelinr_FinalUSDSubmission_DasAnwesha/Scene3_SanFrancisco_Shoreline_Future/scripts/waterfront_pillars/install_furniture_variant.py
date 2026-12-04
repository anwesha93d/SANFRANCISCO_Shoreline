"""Install the alternate overlook furniture while preserving movement keys."""
import os
import omni.usd
from pxr import Sdf, Usd, UsdGeom

folder=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars'
old=os.path.join(folder,'Waterfront_Reference_Models_Telescoping.usdc')
new=os.path.join(folder,'Waterfront_Reference_Models_Telescoping_Furniture.usdc')
if not os.path.isfile(new): raise RuntimeError('Furniture asset not found; no changes made.')
s=omni.usd.get_context().get_stage()
if not s: raise RuntimeError('Open the waterfront scene first.')
root=s.GetRootLayer()
if s.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('The root layer must be the editable target; no changes made.')
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
if not ref or not ref.IsLoaded(): raise RuntimeError('Overlook not available; no changes made.')
payload=ref.GetMetadata('payload')
items=list(payload.GetAppliedItems()) if payload else []
norm=lambda p: os.path.normcase(os.path.normpath(p.replace('/',os.sep)))
if len(items)!=1 or norm(items[0].assetPath)!=norm(old): raise RuntimeError('The overlook is not using the expected telescoping asset; no changes made.')
prim_spec=root.GetPrimAtPath(ref.GetPath())
if not prim_spec or not prim_spec.HasInfo('payload'): raise RuntimeError('Expected root-layer payload not found; no changes made.')
old_opinion=prim_spec.GetInfo('payload')
paths=['MOVING_overlook_deck','Bench_seat','Bench_seat_001','Bench_back','Bench_back_001','Planter','Planter_001']
expected=[float(i) for i in range(0,701,100)]
before={}
for name in paths:
    p=s.GetPrimAtPath(ref.GetPath().AppendChild(name))
    a=p.GetAttribute('xformOp:translate') if p else None
    if not a or a.GetTimeSamples()!=expected: raise RuntimeError('Expected movement keys missing on '+name+'; no changes made.')
    before[name]=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p).ExtractTranslation() for t in (0,700)]
try:
    if not ref.GetPayloads().SetPayloads([Sdf.Payload(new.replace('\\','/'))]): raise RuntimeError('Could not replace payload.')
    for name in paths:
        p=s.GetPrimAtPath(ref.GetPath().AppendChild(name))
        if not p or p.GetAttribute('xformOp:translate').GetTimeSamples()!=expected: raise RuntimeError('Movement keys missing on '+name+'.')
        for i,t in enumerate((0,700)):
            now=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p).ExtractTranslation()
            if (now-before[name][i]).GetLength()>0.0001: raise RuntimeError('Position changed on '+name+'.')
    if not s.GetPrimAtPath(ref.GetPath().AppendPath('Planter/TreeLeafClusters_0')): raise RuntimeError('Tree detail did not compose.')
    if not s.GetPrimAtPath(ref.GetPath().AppendPath('Bench_seat/TeakSeatSlat_00')): raise RuntimeError('Bench detail did not compose.')
except Exception:
    prim_spec.SetInfo('payload',old_opinion)
    print('Furniture update stopped; previous overlook payload restored.')
    raise
print('Revised benches and planters installed. Platform movement keys preserved.')
print('Preview frames 0 and 700 before saving; this is a visual concept.')
