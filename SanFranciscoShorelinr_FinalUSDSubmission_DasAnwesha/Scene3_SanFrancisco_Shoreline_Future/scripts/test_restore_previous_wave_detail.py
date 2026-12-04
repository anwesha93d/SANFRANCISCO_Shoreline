import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
import reduce_water_reflections as soft
import restore_previous_wave_detail as waves

path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s = Usd.Stage.Open(path, Usd.Stage.LoadNone)
assert s
# Test an in-memory image of the live stage if the saved scene predates the
# softened material. Never save this stage or alter the source asset.
p = s.GetPrimAtPath(waves.SHADER)
asset = p.GetAttribute('info:mdl:sourceAsset').Get()
if 'water_soft_reflection.mdl' not in asset.path.lower():
    soft.apply(s, soft.preflight(s))
before = s.GetRootLayer().ExportToString()
plan = waves.preflight(s)
snapshot = plan['snapshot']
waves.apply(s, plan)
assert waves._snapshot(s) == snapshot
assert p.GetAttribute('info:mdl:sourceAsset').Get().resolvedPath
assert 'water_ocean_material_reference.mdl' in p.GetAttribute('info:mdl:sourceAsset').Get().path.lower()
try:
    waves.preflight(s)
    raise AssertionError('Duplicate application was not rejected.')
except RuntimeError:
    pass
waves.rollback(s, plan)
assert s.GetRootLayer().ExportToString() == before
plan = waves.preflight(s)
original = waves._snapshot
def fail(stage):
    raise RuntimeError('injected validation failure')
waves._snapshot = fail
try:
    waves.apply(s, plan)
    raise AssertionError('Failure injection was not triggered.')
except RuntimeError as error:
    assert 'injected validation failure' in str(error)
finally:
    waves._snapshot = original
assert s.GetRootLayer().ExportToString() == before
print('PASS: original wave surface, all water inputs and animations, duplicate guard and exact rollback; scene not saved.')
