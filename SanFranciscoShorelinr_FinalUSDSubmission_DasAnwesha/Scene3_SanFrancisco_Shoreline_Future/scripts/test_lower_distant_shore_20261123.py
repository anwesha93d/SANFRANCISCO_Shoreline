import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import lower_distant_shore_20261123 as m
import repair_rocky_shore_20261123 as repair
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
root=s.GetRootLayer(); initial=root.ExportToString()
for finished in (False,True):
    if finished:
        p=repair.preflight(s);repair.apply(s,p)
    before=root.ExportToString();plan=m.preflight(s)
    assert plan['finish']==finished
    m.apply(s,plan)
    assert m._helper()._snapshot(s)==plan['snapshot']
    assert abs(m._helper()._bounds(s.GetPrimAtPath(m.LAND),0).GetMax()[1]-(plan['landy']-45))<.03
    assert abs(m._helper()._bounds(s.GetPrimAtPath(m.WATER),0).GetMax()[1]-plan['water0'])<.001
    assert abs(m._helper()._bounds(s.GetPrimAtPath(m.WATER),1120).GetMax()[1]-plan['waterend'])<.001
    try:m.preflight(s);raise AssertionError('Expected duplicate guard')
    except RuntimeError as e:assert 'already applied' in str(e)
    m.rollback(s,plan);assert root.ExportToString()==before
    plan=m.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
    try:m.apply(s,plan);raise AssertionError('Expected injected failure')
    except RuntimeError as e:assert 'animation changed' in str(e)
    assert root.ExportToString()==before
    if finished:repair.rollback(s,p);assert root.ExportToString()==initial
    print('PASS lower 45 cm, move shoreline together, unchanged water and animation, exact rollback; optional natural finish:',finished,flush=True)
