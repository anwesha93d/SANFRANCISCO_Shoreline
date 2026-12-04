import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, Sdf
import enhance_bridge_orange as m
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(src,Usd.Stage.LoadNone);s.Load(str(m.BRIDGE));root=s.GetRootLayer();before=root.ExportToString()
p=m.preflight(s);m.apply(s,p)
assert tuple(round(x,2) for x in p['color'].Get()) == (.84,.22,.11)
assert m._snapshot(s)==p['animation']
try: m.preflight(s); raise AssertionError('duplicate guard failed')
except RuntimeError: pass
m.rollback(s,p);assert root.ExportToString()==before
plan=m.preflight(s);orig=m._snapshot
def fail(stage): raise RuntimeError('injected')
m._snapshot=fail
try:
 try:m.apply(s,plan);raise AssertionError('failed injection')
 except RuntimeError as e:assert 'injected' in str(e)
finally:m._snapshot=orig
assert root.ExportToString()==before
print('PASS: bridge color, preserved transforms and motion, duplicate guard, exact rollback')
