import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,Sdf
import preview_research_thermometer_20261124 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
deck=UsdGeom.Xform.Define(s,m.DECK);op=deck.AddTranslateOp();op.Set(Gf.Vec3d(850,151.1,1820))
for t,r in zip(m.TIMES,m.RISES):op.Set(Gf.Vec3d(850,151.1+r,1820),Usd.TimeCode(t))
before=s.GetRootLayer().ExportToString();deckmotion=tuple(op.Get(Usd.TimeCode(t)) for t in m.TIMES)
plan=m.preflight(s);m.apply(s,plan)
level=UsdGeom.Xformable(s.GetPrimAtPath(m.METER.AppendChild('RiseFill'))).GetOrderedXformOps()
assert len(level)==2
for t,r in plan['samples']:
    h=max(.1,m.SCALE*r);assert abs(level[1].Get(t)[1]-h)<.001
    assert abs(level[0].Get(t)[1]-(m.BASE+h/2))<.001
for value in (0,50,100,150):
    assert s.GetPrimAtPath(m.METER.AppendChild('Tick_%d'%value)) and s.GetPrimAtPath(m.METER.AppendChild('TickLabel_%d'%value))
for label in ('Title','Units','Baseline'):
    mesh=UsdGeom.Mesh(s.GetPrimAtPath(m.METER.AppendChild(label)));assert mesh.GetPointsAttr().Get()
cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'])
def local_range(name):
    return cache.ComputeRelativeBound(s.GetPrimAtPath(m.METER.AppendChild(name)),s.GetPrimAtPath(m.METER)).ComputeAlignedRange()
face=local_range('InsetFace')
for name in ('Title','Baseline','Units','TickLabel_0','TickLabel_50','TickLabel_100','TickLabel_150'):
    b=local_range(name)
    print('LAYOUT',name,b,face,flush=True)
    assert b.GetMin()[0]>=face.GetMin()[0] and b.GetMax()[0]<=face.GetMax()[0] and b.GetMin()[1]>=face.GetMin()[1] and b.GetMax()[1]<=face.GetMax()[1],name
for lower,upper in (('Baseline','Title'),('Units','Baseline'),('TickLabel_150','Units')):
    assert local_range(lower).GetMax()[1]+1.<local_range(upper).GetMin()[1],(lower,upper)
assert tuple(op.Get(Usd.TimeCode(t)) for t in m.TIMES)==deckmotion
assert plan['helper']._snapshot(s)==plan['snapshot']
for t,r in plan['samples']:
    transform=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(s.GetPrimAtPath(m.METER));p=transform.Transform(Gf.Vec3d(0))
    assert abs(p[0]-1045)<.05 and abs(p[2]-1675)<.05 and abs(p[1]-(151.1+r))<.05
try:m.preflight(s);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already present' in str(e)
m.rollback(s,plan);assert s.GetRootLayer().ExportToString()==before
plan=m.preflight(s);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,plan);raise AssertionError('Expected failure')
except RuntimeError as e:assert 'animation changed' in str(e)
assert s.GetRootLayer().ExportToString()==before
print('PASS thermometer values match exact water keys, zero baseline, calibrated 0/50/100/150 cm ticks, position and animated deck; duplicate and rollback',flush=True)
