import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import install_guided_flood_barrier_20261123 as barrier
import preview_barrier_overtopping_20261123 as old_fx
import preview_upright_guided_barrier_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
barrier.apply(s,barrier.preflight(s))
root=s.GetRootLayer()
for with_fx in (False,True):
    if with_fx:old_fx.apply(s,old_fx.preflight(s))
    before=root.ExportToString();p=m.preflight(s)
    assert p['old_fx']==with_fx
    assert p['data']['first_overtop_frame']==994 and abs(p['data']['final_overtop_cm']-24.112)<.1
    m.apply(s,p)
    assert not s.GetPrimAtPath(m.OLD_FX) or not s.GetPrimAtPath(m.OLD_FX).IsActive()
    assert s.GetPrimAtPath(m.ROOT).GetAttribute(m.MARK).Get()
    assert tuple(p['parts'][0].Get())==(60.,180.,300.)
    assert len(p['motion'].GetTimeSamples())==1241
    for t in (0,180,640,994,1120,1240):assert abs(p['motion'].Get(t)[1]-p['water_y']-p['samples'][t])<1e-5
    assert p['helper']._snapshot(s)==p['snapshot']
    try:m.preflight(s);raise AssertionError('Duplicate not blocked')
    except RuntimeError as e:assert 'already applied' in str(e)
    m.rollback(s,p);assert root.ExportToString()==before
    p=m.preflight(s);p['helper']._snapshot=lambda stage:('injected mismatch',)
    try:m.apply(s,p);raise AssertionError('Expected failure')
    except RuntimeError as e:assert 'animation changed unexpectedly' in str(e)
    assert root.ExportToString()==before
    print('PASS vertical barrier, PhysX guide stop, threshold, animation and exact rollback; prior cartoon effect:',with_fx,flush=True)
