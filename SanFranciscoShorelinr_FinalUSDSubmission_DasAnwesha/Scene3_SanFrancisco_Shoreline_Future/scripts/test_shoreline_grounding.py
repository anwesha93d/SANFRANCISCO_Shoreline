from pxr import Usd
import shoreline_grounding_module as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
before=s.GetRootLayer().ExportToString()
p=m.preflight(s)
print('shore pairs',[(tuple(round(z,1) for z in a),tuple(round(z,1) for z in b)) for a,b in p['shore']])
m.apply(s,p)
assert s.GetPrimAtPath(m.PATH)
m.rollback(s,p)
after=s.GetRootLayer().ExportToString()
assert before==after, 'root layer differs after rollback'
print('PASS applied, validated, rolled back without saved scene changes')
p=m.preflight(s)
original_bound=m._bound
def forced_failure(*args):
    raise RuntimeError('forced failure after authoring the bank')
m._bound=forced_failure
try:
    m.apply(s,p)
    raise AssertionError('injected failure did not occur')
except RuntimeError as e:
    assert str(e)=='forced failure after authoring the bank'
finally:
    m._bound=original_bound
assert not s.GetPrimAtPath(m.PATH)
assert before==s.GetRootLayer().ExportToString(), 'root layer differs after failed apply'
print('PASS forced failure restored original scene')
