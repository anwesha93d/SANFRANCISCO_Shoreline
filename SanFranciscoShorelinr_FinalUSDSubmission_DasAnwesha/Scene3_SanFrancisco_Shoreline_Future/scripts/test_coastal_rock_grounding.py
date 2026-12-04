from pxr import Usd, UsdGeom, Sdf
import coastal_rock_grounding as m

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path, Usd.Stage.LoadNone)
stage.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
before=stage.GetRootLayer().ExportToString()
plan=m.preflight(stage)
original_mesh=m._mesh
calls=[0]
def fail_mesh(*args):
    calls[0]+=1
    if calls[0]==4: raise RuntimeError('injected construction failure')
    return original_mesh(*args)
m._mesh=fail_mesh
try:
    m.apply(stage,plan)
    raise AssertionError('Expected injected construction failure')
except RuntimeError as e:
    assert str(e)=='injected construction failure'
finally:
    m._mesh=original_mesh
assert stage.GetRootLayer().ExportToString()==before,'Interrupted construction changed root content'
print('PASS: interrupted construction rolled back exactly')
plan=m.preflight(stage)
m.apply(stage,plan)
assert UsdGeom.Imageable(stage.GetPrimAtPath(m.BASE)).ComputeVisibility(0)==UsdGeom.Tokens.invisible
assert stage.GetPrimAtPath(m.NEW.AppendChild('ShoreRocks'))
try:
    m.preflight(stage)
    raise AssertionError('Duplicate not rejected')
except RuntimeError:
    pass
m.rollback(stage,plan)
assert not stage.GetPrimAtPath(m.NEW)
assert UsdGeom.Imageable(stage.GetPrimAtPath(m.BASE)).ComputeVisibility(0)==UsdGeom.Tokens.inherited
assert stage.GetRootLayer().ExportToString()==before,'Root content changed after rollback'
print('PASS: install and exact rollback; scene not saved')
