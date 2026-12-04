"""Install the prepared telescoping overlook and its water-driven animation.

Run once in the open Composer stage. No files are saved. This is a visual
animation, not buoyancy, and does not animate the shore-side connector.
"""
import os
import omni.usd
from pxr import Sdf, Usd, UsdGeom

folder = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
silver = os.path.join(folder, 'waterfront_pillars', 'Waterfront_Reference_Models_SilverSupports.usdc')
telescoping = os.path.join(folder, 'waterfront_pillars', 'Waterfront_Reference_Models_Telescoping.usdc')
anim_script = os.path.join(folder, 'waterfront_csv_overlook.py')
for path in (silver, telescoping, anim_script):
    if not os.path.isfile(path):
        raise RuntimeError('Required file missing: ' + path + '; no changes made.')

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront stage first; no changes made.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('The root layer must be the editable target; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
    raise RuntimeError('Expected a Y-up stage in centimeters; no changes made.')
if stage.GetInterpolationType() != Usd.InterpolationTypeLinear:
    raise RuntimeError('Expected linear interpolation; no changes made.')
ref = stage.GetPrimAtPath('/World/Waterfront_Reference_Models')
water = stage.GetPrimAtPath('/World/Water')
node = stage.GetPrimAtPath('/World/PushGraph/WaterCurveNode')
if not ref or not ref.IsLoaded() or not water or not node or not node.IsActive():
    raise RuntimeError('Expected the loaded overlook, water, and active old node; no changes made.')
if node.GetAttribute('node:type').Get() != 'omni.anim.curve.core.AnimCurve':
    raise RuntimeError('Unexpected old node type; no changes made.')
if list(node.GetRelationship('inputs:Prim').GetTargets()) != [Sdf.Path('/World/Water')]:
    raise RuntimeError('Old node target differs from the inspected water; no changes made.')
payload = ref.GetMetadata('payload')
items = list(payload.GetAppliedItems()) if payload else []
norm = lambda p: os.path.normcase(os.path.normpath(p.replace('/', os.sep)))
if len(items) != 1 or norm(items[0].assetPath) != norm(silver):
    raise RuntimeError('Current overlook payload differs from the inspected silver asset; no changes made.')
move = water.GetAttribute('xformOp:translate')
times = list(range(0, 701, 100))
expected = [0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]
def check_water():
    if not move or list(move.GetTimeSamples()) != times:
        raise RuntimeError('Water keys do not match the expected data.')
    start = move.Get(0)
    if start is None:
        raise RuntimeError('Cannot read the starting water value.')
    for t, rise in zip(times, expected):
        val = move.Get(t)
        if val is None or abs(val[1] - start[1] - rise) > 1e-4 or abs(val[0] - start[0]) > 1e-4 or abs(val[2] - start[2]) > 1e-4:
            raise RuntimeError('Water frame %s differs from the expected data.' % t)
check_water()

# Snapshot only the exact root-layer metadata opinions this script changes.
node_spec = root.GetPrimAtPath(node.GetPath())
ref_spec = root.GetPrimAtPath(ref.GetPath())
if not node_spec or not ref_spec:
    raise RuntimeError('Expected root-layer node and payload specs; no changes made.')
had_active = node_spec.HasInfo('active')
old_active = node_spec.GetInfo('active') if had_active else None
had_payload = ref_spec.HasInfo('payload')
old_payload = ref_spec.GetInfo('payload') if had_payload else None

namespace = {'__name__': 'waterfront_platform_import'}
with open(anim_script, encoding='utf-8') as f:
    exec(compile(f.read(), anim_script, 'exec'), namespace)
try:
    if not node.SetActive(False) or stage.GetPrimAtPath(node.GetPath()).IsActive():
        raise RuntimeError('Could not deactivate the old water node.')
    check_water()
    if not ref.GetPayloads().SetPayloads([Sdf.Payload(telescoping.replace('\\', '/'))]):
        raise RuntimeError('Could not install the telescoping overlook asset.')
    namespace['animate_overlook'](stage)
except Exception:
    # animate_overlook rolls back its own sample writes if it fails.
    if had_payload:
        ref_spec.SetInfo('payload', old_payload)
    else:
        ref_spec.ClearInfo('payload')
    if had_active:
        node_spec.SetInfo('active', old_active)
    else:
        node_spec.ClearInfo('active')
    print('Platform update failed. Restored the prior root-layer payload and node activity.')
    raise

print('Platform installation complete. The old water node is inactive, not deleted.')
print('Verify frames 0, 200, and 700, then play/stop and check water keys again.')
print('The fixed shore connector may separate as the platform rises.')
print('The stage has not been saved. This is visual animation, not simulated buoyancy.')
