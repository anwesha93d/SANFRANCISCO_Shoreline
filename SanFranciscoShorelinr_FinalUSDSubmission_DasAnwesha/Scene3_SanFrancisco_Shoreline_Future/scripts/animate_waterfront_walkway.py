"""Animate the existing concept walkway between the moving deck and shore.

This authors a visually articulated connection, not an engineering design,
accessible route, or a physics simulation. It does not save the stage.
"""
import re
from collections import Counter
import omni.usd
from pxr import Gf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront scene first.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Select the editable root layer; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01) > 1e-8:
    raise RuntimeError('Expected the Y-up centimeter stage; no changes made.')
if stage.GetInterpolationType() != Usd.InterpolationTypeLinear:
    raise RuntimeError('Expected linear interpolation; no changes made.')
ref = stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
water = stage.GetPrimAtPath('/World/Water')
if not ref or not ref.IsLoaded() or not deck or not water:
    raise RuntimeError('The waterfront reference, deck, or water is missing; no changes made.')
times = list(range(0,701,100))
rise_cm = [0,9.144,18.288,33.528,54.864,79.248,103.632,134.112]
deck_pos = deck.GetAttribute('xformOp:translate')
water_pos = water.GetAttribute('xformOp:translate')
if not deck_pos or not water_pos or deck_pos.GetTimeSamples() != times or water_pos.GetTimeSamples() != times:
    raise RuntimeError('Expected deck and water decade keys; no changes made.')
base = Gf.Vec3d(deck_pos.Get(0))
water_base = Gf.Vec3d(water_pos.Get(0))
deck_delta = []
ref_world = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(ref)
water_parent_world = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(water.GetParent())
for t, expected in zip(times,rise_cm):
    delta = Gf.Vec3d(deck_pos.Get(t)) - base
    water_delta = Gf.Vec3d(water_pos.Get(t)) - water_base
    if abs(delta[0]) > 1e-5 or abs(delta[1]) > 1e-5 or abs(delta[2] * 100 - expected) > .001:
        raise RuntimeError('Unexpected deck motion at frame %s; no changes made.' % t)
    if abs(water_delta[0]) > 1e-5 or abs(water_delta[2]) > 1e-5 or abs(water_delta[1] - expected) > .001:
        raise RuntimeError('Unexpected water motion at frame %s; no changes made.' % t)
    cache=UsdGeom.XformCache(Usd.TimeCode(t))
    ref_now=cache.GetLocalToWorldTransform(ref)
    water_parent_now=cache.GetLocalToWorldTransform(water.GetParent())
    if any(abs(ref_now[i][j]-ref_world[i][j]) > 1e-6 or abs(water_parent_now[i][j]-water_parent_world[i][j]) > 1e-6 for i in range(4) for j in range(4)):
        raise RuntimeError('A parent transform moves over time; no changes made.')
    if (ref_world.TransformDir(delta)-water_parent_world.TransformDir(water_delta)).GetLength() > .001:
        raise RuntimeError('Deck and water world movement differ; no changes made.')
    deck_delta.append(delta[2])

expected_families = {'SEPARATE_connection_deck':1,'Connection_guardrail':6,'Connection_post':6,'Connection_end_plate':1,'Concept_hinge':1}
pieces=[]
counts=Counter()
for prim in ref.GetChildren():
    family = re.sub(r'_\d+$', '', prim.GetName())
    if family in expected_families:
        counts[family] += 1
        pieces.append((prim,family))
if dict(counts) != expected_families:
    raise RuntimeError('Unexpected connection pieces %s; no changes made.' % dict(counts))

op_name = 'xformOp:transform:waterfrontWalkwayMotion'
originals=[]
for prim,family in pieces:
    xform=UsdGeom.Xformable(prim)
    if not xform or xform.GetResetXformStack() or prim.GetAttribute(op_name):
        raise RuntimeError('Unexpected or already animated connection %s; no changes made.' % prim.GetPath())
    if root.GetAttributeAtPath(prim.GetPath().AppendProperty('xformOpOrder')):
        raise RuntimeError('Existing root-layer transform order on %s; no changes made.' % prim.GetPath())
    if any(op.GetAttr().GetTimeSamples() for op in xform.GetOrderedXformOps()):
        raise RuntimeError('Existing connection motion on %s; no changes made.' % prim.GetPath())
    originals.append((prim,family,Gf.Matrix4d(xform.GetLocalTransformation())))

# Reference asset is Z-up in meters. These are its documented endpoint x positions.
shore_x=8.6
deck_x=5.8
span=shore_x-deck_x
connection=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/SEPARATE_connection_deck')
bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeRelativeBound(connection,ref).ComputeAlignedRange()
if bbox.IsEmpty() or abs(bbox.GetMin()[0]-deck_x) > .02 or abs(bbox.GetMax()[0]-shore_x) > .02:
    raise RuntimeError('The connection geometry has different endpoints; no changes made.')
def movement(rise,hinge=False):
    m=Gf.Matrix4d(1)
    if hinge:
        m[3,2]=rise
    else:
        # Preserve x/y: z' = z + rise * (shore_x - x) / span.
        m[0,2]=-rise/span
        m[3,2]=shore_x*rise/span
    return m

written=[]
try:
    for prim,family,original in originals:
        xf=UsdGeom.Xformable(prim)
        op=xf.AddTransformOp(opSuffix='waterfrontWalkwayMotion',precision=UsdGeom.XformOp.PrecisionDouble)
        written.append(prim.GetPath())
        xf.SetXformOpOrder([op])
        op.Set(original, Usd.TimeCode.Default())
        for t,rise in zip(times,deck_delta):
            if not op.Set(original * movement(rise, family=='Concept_hinge'),Usd.TimeCode(t)):
                raise RuntimeError('Could not key connection at %s frame %s' % (prim.GetPath(),t))
    # Confirm the frame-700 walkway end follows the deck and the shore end stays fixed.
    item=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/SEPARATE_connection_deck')
    xf=UsdGeom.Xformable(item)
    matrix0=xf.GetLocalTransformation(Usd.TimeCode(0))
    matrix7=xf.GetLocalTransformation(Usd.TimeCode(700))
    # Convert known deck and shore endpoints into the piece's local coordinates.
    local_deck=matrix0.GetInverse().Transform(Gf.Vec3d(deck_x,0,1.63))
    local_shore=matrix0.GetInverse().Transform(Gf.Vec3d(shore_x,0,1.63))
    moved=matrix7.Transform(local_deck)-matrix0.Transform(local_deck)
    fixed=matrix7.Transform(local_shore)-matrix0.Transform(local_shore)
    if abs(moved[2]-deck_delta[-1]) > .0001 or abs(moved[0]) > .0001 or fixed.GetLength() > .0001:
        raise RuntimeError('Connection endpoints did not match expected movement.')
except Exception:
    for path in reversed(written):
        prim_spec=root.GetPrimAtPath(path)
        if prim_spec:
            for name in (op_name,'xformOpOrder'):
                prop=prim_spec.properties.get(name)
                if prop:
                    prim_spec.RemoveProperty(prop)
    print('Connection update failed; new transform opinions were removed.')
    raise

print('Walkway, rails, posts and deck hinge now follow the moving platform at 8 points.')
print('Shore end stays fixed; verify the whole animation in the viewport before saving.')
print('Concept only: 1.341 m rise over a 2.8 m span is steep; accessibility and physics are not established.')
