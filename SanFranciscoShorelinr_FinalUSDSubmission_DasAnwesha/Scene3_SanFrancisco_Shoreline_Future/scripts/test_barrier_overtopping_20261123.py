import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import install_guided_flood_barrier_20261123 as barrier
import preview_barrier_overtopping_20261123 as fx
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
barrier.apply(s,barrier.preflight(s))
root=s.GetRootLayer();before=root.ExportToString();plan=fx.preflight(s)
assert len(plan['forms'])==125
for frame in (0,350,1240):
 assert plan['forms'][frame//10][5]==0 and plan['forms'][frame//10][6]==0
for frame in fx.EVENTS:
 wave,lip,ribbons,spray,frontfoam,pulse,flow,crest=plan['forms'][frame//10]
 assert crest>45 and flow>.8
 center=20
 assert abs(wave[center*8][1]-lip[center*3+2][1])<.01
 assert wave[center*8][0]>0 and lip[center*3][0]<0
 assert ribbons[0][0]<0 and ribbons[-1][1]<46
 assert max(x[1] for x in spray)>46
 assert len(frontfoam)==136 and min(x[0] for x in frontfoam)>30
fx.apply(s,plan)
for name in ('ApproachingWave','FoamCrest','OverflowRivulets','OverCrestSpray','WaveFrontFoam'):
 m=UsdGeom.Mesh(s.GetPrimAtPath(fx.FX.AppendChild(name)))
 assert len(m.GetPointsAttr().GetTimeSamples())==125
 assert len(m.GetPointsAttr().Get(500))>0
assert s.GetPrimAtPath(fx.FX).GetCustomDataByKey('description')
assert fx._helper()._snapshot(s)==plan['snapshot']
try:fx.preflight(s);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already present' in str(e)
fx.rollback(s,plan);assert root.ExportToString()==before
plan=fx.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:fx.apply(s,plan);raise AssertionError('Expected injected failure')
except RuntimeError as e:assert 'changed unexpectedly' in str(e)
assert root.ExportToString()==before
print('PASS localized incoming waves join crest; overtopping ribbons; preserved panel trajectory, loop, duplicate guard and failure rollback',flush=True)
