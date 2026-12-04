import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom,Sdf
import research_scientists_deck_20261124 as deck
import preview_research_thermometer_20261124 as meter
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
deck.apply(s,deck.preflight(s));root=s.GetRootLayer();before=root.ExportToString()
p=meter.preflight(s);meter.apply(s,p)
for t in (0,310,620,930,1120,1240):
    cache=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'])
    bound=cache.ComputeWorldBound(s.GetPrimAtPath(meter.METER)).ComputeAlignedRange()
    for sex in ('Male','Female'):
        person=cache.ComputeWorldBound(s.GetPrimAtPath(meter.DECK.AppendChild('Researcher_'+sex))).ComputeAlignedRange()
        assert not all(bound.GetMin()[i]<person.GetMax()[i] and person.GetMin()[i]<bound.GetMax()[i] for i in range(3)),(t,sex,bound,person)
assert p['helper']._snapshot(s)==p['snapshot']
meter.rollback(s,p);assert root.ExportToString()==before
print('PASS actual research deck, meter motion, researcher clearance at six frames and rollback',flush=True)
