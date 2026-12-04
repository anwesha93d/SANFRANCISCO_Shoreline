"""Read-only inspection of the open waterfront before changing the overlook."""
import omni.usd
from pxr import UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
print('STAGE:', stage.GetRootLayer().identifier)
print('EDIT LAYER:', stage.GetEditTarget().GetLayer().identifier)
print('Y-UP / METERS PER UNIT:', UsdGeom.GetStageUpAxis(stage), UsdGeom.GetStageMetersPerUnit(stage))
water = stage.GetPrimAtPath('/World/Water')
ref = stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
node = stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode')
print('OVERLOOK PAYLOAD:', ref.GetMetadata('payload') if ref else 'NOT FOUND')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
deck_move = deck.GetAttribute('xformOp:translate') if deck else None
print('DECK POSITION KEYS:', deck_move.GetTimeSamples() if deck_move else 'NOT FOUND')
water_move = water.GetAttribute('xformOp:translate') if water else None
print('WATER KEYS:', water_move.GetTimeSamples() if water_move else 'NOT FOUND')
if water_move:
    for frame in (0, 200, 700):
        print('WATER FRAME', frame, ':', water_move.Get(frame))
print('OLD WATER NODE ACTIVE:', node.IsActive() if node else 'NOT FOUND')
if node:
    for attr in node.GetAttributes():
        if attr.HasAuthoredValueOpinion() or attr.GetConnections():
            print('NODE ATTRIBUTE:', attr.GetName(), '=', attr.Get(), 'CONNECTIONS:', attr.GetConnections())
    for rel in node.GetRelationships():
        if rel.GetTargets():
            print('NODE RELATIONSHIP:', rel.GetName(), '=', rel.GetTargets())
print('CHECK COMPLETE — no scene changes made.')
