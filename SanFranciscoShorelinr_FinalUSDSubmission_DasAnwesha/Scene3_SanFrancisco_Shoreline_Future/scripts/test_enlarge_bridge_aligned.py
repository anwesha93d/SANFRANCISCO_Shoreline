import os,sys
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf,UsdGeom,Gf
import enlarge_bridge_aligned as m
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',load=Usd.Stage.LoadNone)
stage.Load('/World/Golden_Gate_Bridge_Connected')
root=stage.GetRootLayer();before=root.ExportToString()
plan=m.preflight(stage);m.apply(stage,plan)
assert m._snapshot(stage)==plan['snapshot']
scale=stage.GetPrimAtPath(m.BRIDGE).GetAttribute('xformOp:scale').Get()
assert all(abs(float(v)-.025)<1e-6 for v in scale)
try:m.preflight(stage);raise AssertionError('Duplicate guard failed')
except RuntimeError:pass
m.rollback(stage,plan)
assert root.ExportToString()==before
print('PASS alignment, movement, duplicate guard, exact restoration')
