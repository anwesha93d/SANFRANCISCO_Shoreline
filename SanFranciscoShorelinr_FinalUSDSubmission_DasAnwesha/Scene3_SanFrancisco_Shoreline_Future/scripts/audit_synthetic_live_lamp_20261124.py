import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
import research_scientists_deck_20261124 as research
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for path in ('/World/Waterfront_Reference_Models','/World/Water','/Guided_Floating_Flood_Barrier_20261123','/Waterfront_Pedestrian_Preview','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
root=s.GetRootLayer();before=root.ExportToString()
mock=UsdGeom.Cube.Define(s,'/World/Waterfront_Reference_Models/MOVING_overlook_deck/MountedDeckLights/SyntheticLoadedLamp');mock.CreateSizeAttr(5.);mock.AddTranslateOp().Set(Gf.Vec3d(0,8,0))
parent=research._bounds(s,research.DECK,0);surface=research._bounds(s,research.DECK.AppendChild('Cube_001'),0)
print('MOCK LIVE PARENT TOP',parent.GetMax()[1],'PHYSICAL SURFACE TOP',surface.GetMax()[1],flush=True)
try:research.preflight(s);raise AssertionError('Old guard unexpectedly passed')
except RuntimeError as e:
 assert 'overlook deck elevation is unexpected' in str(e),str(e)
print('PASS reproduces user failure when an attached lamp adds higher bounds',flush=True)
assert root.ImportFromString(before) and root.ExportToString()==before
