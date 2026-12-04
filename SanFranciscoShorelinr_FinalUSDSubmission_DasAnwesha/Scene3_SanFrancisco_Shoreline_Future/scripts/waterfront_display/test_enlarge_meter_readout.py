import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
import enlarge_meter_readout as m

stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
root=stage.GetRootLayer(); before=root.ExportToString()
plan=m.preflight(stage); m.apply(stage,plan)
assert m._snapshot(stage)==plan['animation']
display=stage.GetPrimAtPath(m.DISPLAY)
box=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False)
for name in ('Labels/YearLabel','Labels/RiseLabel','Labels/Subtitle'):
    p=stage.GetPrimAtPath(m.DISPLAY.AppendPath(name))
    bound=box.ComputeRelativeBound(p,display).ComputeAlignedRange()
    print(name, 'local range',bound)
try:
    m.preflight(stage)
    raise AssertionError('Duplicate install accepted')
except RuntimeError:
    pass
m.rollback(stage,plan)
assert root.ExportToString()==before
print('PASS: meter labels/digits, unchanged animation and exact rollback; source not saved')
