import install_foreground_stone_seawall as m
from pxr import Usd, Sdf

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path, Usd.Stage.LoadNone)
stage.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
before=stage.GetRootLayer().ExportToString()
original=m._cube
calls=[0]
def fail(*args):
    calls[0]+=1
    if calls[0]==4: raise RuntimeError('injected failure')
    return original(*args)
m._cube=fail
try:
    m.install(stage)
    raise AssertionError('Expected injected failure')
except RuntimeError as e:
    assert str(e)=='injected failure',str(e)
finally:
    m._cube=original
assert not stage.GetPrimAtPath(m.FACING)
assert stage.GetRootLayer().ExportToString()==before, 'Rollback changed root-layer content'
print('PASS: interrupted installation removed facing')
m.install(stage)
assert stage.GetPrimAtPath(m.FACING)
print('PASS: facing installed on isolated stage')
after=stage.GetRootLayer().ExportToString()
try:
    m.install(stage)
    raise AssertionError('Expected duplicate guard')
except RuntimeError as e:
    assert 'already exists' in str(e),str(e)
assert stage.GetRootLayer().ExportToString()==after
print('PASS: repeated execution guarded; stage not saved')
