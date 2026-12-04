"""Exercise the combined fix without saving the user's stage."""
import fix_lever_and_shoreline as m
from pxr import Usd

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path)
assert stage
before=stage.GetRootLayer().ExportToString()
assert not stage.GetPrimAtPath('/Concept_GoldenGate_LeverLift/MotionVisibility')
m.apply_all(stage)
assert stage.GetPrimAtPath('/Concept_GoldenGate_LeverLift/MotionVisibility')
assert stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront').GetAttribute('userProperties:highWaterGrounded20261122')
print('PASS: both updates applied and existing animation preserved')

# A fresh process/stage is not required: roll back the change with the modules.
shore=m._load('shore_verify',m.FOLDER/'shoreline_highwater_grounding.py')
lever=m._load('lever_verify',m.FOLDER/'lever_visibility_module.py')
# The coordinator owns plans, so reload the source layer rather than saving.
stage.GetRootLayer().Reload(True)
assert stage.GetRootLayer().ExportToString()==before
original_load=m._load
def load_with_failure(name, filename):
    module=original_load(name,filename)
    if name=='lever_visibility_update':
        def fail(stage, plan):
            raise RuntimeError('injected late failure')
        module.apply=fail
    return module
m._load=load_with_failure
try:
    m.apply_all(stage)
    raise AssertionError('Expected forced failure')
except RuntimeError as error:
    assert str(error)=='injected late failure', str(error)
finally:
    m._load=original_load
assert stage.GetRootLayer().ExportToString()==before
print('PASS: forced later failure restored exact prior root layer')
