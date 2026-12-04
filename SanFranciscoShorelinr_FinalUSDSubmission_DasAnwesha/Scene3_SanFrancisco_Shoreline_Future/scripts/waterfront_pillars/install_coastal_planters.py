"""Install a compact-planting model on the existing animated overlook."""
import os
import omni.usd
from pxr import Sdf, Usd, UsdGeom

folder=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars'
old=os.path.join(folder,'Waterfront_Reference_Models_Telescoping_Furniture.usdc')
new=os.path.join(folder,'Waterfront_Reference_Models_CoastalPlanters.usdc')
if not os.path.isfile(new): raise RuntimeError('Revised planting asset missing; no changes made.')
stage=omni.usd.get_context().get_stage()
if not stage: raise RuntimeError('Open the waterfront scene first.')
root=stage.GetRootLayer()
if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer; no changes made.')
ref=stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
if not ref or not ref.IsLoaded(): raise RuntimeError('The overlook is not loaded; no changes made.')
payload=ref.GetMetadata('payload');items=list(payload.GetAppliedItems()) if payload else []
norm=lambda p: os.path.normcase(os.path.normpath(p.replace('/',os.sep)))
if len(items)!=1 or norm(items[0].assetPath)!=norm(old): raise RuntimeError('The existing furniture payload differs from the expected one; no changes made.')
spec=root.GetPrimAtPath(ref.GetPath())
if not spec or not spec.HasInfo('payload'): raise RuntimeError('No root payload opinion found; no changes made.')
old_payload=spec.GetInfo('payload')
names=('MOVING_overlook_deck','Bench_seat','Bench_seat_001','Planter','Planter_001','SEPARATE_connection_deck')
before={}
for name in names:
    p=stage.GetPrimAtPath(ref.GetPath().AppendChild(name))
    if not p: raise RuntimeError('Missing part '+name+'; no changes made.')
    xf=UsdGeom.Xformable(p)
    before[name]=(list(xf.GetXformOpOrderAttr().Get()),[xf.GetLocalTransformation(Usd.TimeCode(t)) for t in (0,200,700)])
try:
    if not ref.GetPayloads().SetPayloads([Sdf.Payload(new.replace('\\','/'))]): raise RuntimeError('Could not install the revised planting payload.')
    for name,(order,transforms) in before.items():
        p=stage.GetPrimAtPath(ref.GetPath().AppendChild(name))
        if not p: raise RuntimeError('Missing part after update: '+name)
        xf=UsdGeom.Xformable(p)
        if list(xf.GetXformOpOrderAttr().Get())!=order: raise RuntimeError('Transform order changed: '+name)
        for i,t in enumerate((0,200,700)):
            if xf.GetLocalTransformation(Usd.TimeCode(t))!=transforms[i]: raise RuntimeError('Animation changed on '+name+' at frame '+str(t))
    for suffix in ('','_001'):
        planter=ref.GetPath().AppendChild('Planter'+suffix)
        leaves=stage.GetPrimAtPath(planter.AppendChild('CoastalBroadLeaves_00'))
        if not leaves or UsdGeom.Imageable(leaves).ComputeVisibility(Usd.TimeCode(0))==UsdGeom.Tokens.invisible: raise RuntimeError('New planting is missing or hidden.')
        for part in ('TreeTrunk','TreeLeafClusters_0','TreeLeafClusters_1','TreeLeafClusters_2'):
            p=stage.GetPrimAtPath(planter.AppendChild(part))
            if not p or UsdGeom.Imageable(p).ComputeVisibility(Usd.TimeCode(0))!=UsdGeom.Tokens.invisible: raise RuntimeError('Previous tree is still visible: '+part)
    for i in range(30):
        p=stage.GetPrimAtPath(ref.GetPath().AppendChild('Plant_leaves'+('' if i==0 else '_%03d'%i)))
        if not p or UsdGeom.Imageable(p).ComputeVisibility(Usd.TimeCode(0))!=UsdGeom.Tokens.invisible: raise RuntimeError('Previous stalks are still visible.')
except Exception:
    spec.SetInfo('payload',old_payload)
    print('Planting update stopped; original payload restored.')
    raise
print('Compact planting installed; original stalks and trees are hidden in the new model.')
print('Existing deck, furniture and walkway movement preserved. The scene has not been saved.')
