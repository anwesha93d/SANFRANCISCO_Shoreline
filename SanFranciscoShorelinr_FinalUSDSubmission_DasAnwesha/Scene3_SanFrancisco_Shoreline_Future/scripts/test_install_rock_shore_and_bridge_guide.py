import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd
import install_rock_shore_and_bridge_guide as combined

src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(src, Usd.Stage.LoadNone)
stage.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
stage.Load(Sdf.Path('/World/Golden_Gate_Bridge_Connected'))
class View:
    view=Gf.Matrix4d(1)
    projection=Gf.Matrix4d(1)
root=stage.GetRootLayer()
before=root.ExportToString()
original=combined._load
def failing_loader(name, filename):
    module=original(name,filename)
    if name=='waterfront_bridge_update':
        def fail(stage, plan):
            raise RuntimeError('injected failure after first update')
        module.apply=fail
    return module
combined._load=failing_loader
try:
    combined.apply_all(stage, View())
    raise AssertionError('Failure injection did not fail')
except RuntimeError as error:
    assert 'injected failure' in str(error), str(error)
assert root.ExportToString()==before, 'Failed update did not restore stage exactly'
combined._load=original
rock,rock_plan,bridge,bridge_plan=combined.apply_all(stage,View())
assert stage.GetPrimAtPath(rock.NEW)
assert stage.GetPrimAtPath(bridge.GUIDE)
assert stage.GetPrimAtPath(bridge.MARKER)
bridge.rollback(stage,bridge_plan)
rock.rollback(stage,rock_plan)
assert root.ExportToString()==before, 'Full rollback was not exact'
print('PASS: combined install, unchanged animations, injected failure, and exact rollback; scene not saved')
