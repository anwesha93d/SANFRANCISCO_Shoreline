"""Build an explicitly incomplete working copy from the newly saved scene.

This applies tested bridge, display and water-meter edits only. It deliberately
does not claim to fix fog or characters. Never writes to the original stage.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import waterfront_bridge_screen_partial_20261126 as bridge
import combined_water_gauges_working_20261126 as combined
source=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
out=Path(__file__).resolve().parent/'SanFrancisco_Waterfront_Partial_Working_20261126.usd'
if out.exists():raise RuntimeError('Refusing to overwrite existing working copy.')
s=Usd.Stage.Open(str(source),Usd.Stage.LoadNone)
if not s:raise RuntimeError('Cannot open saved source.')
for path in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Concept_GoldenGate_LeverLift','/Floating_Rise_Thermometer_20261126'):
 s.Load(Sdf.Path(path))
for p in ('/Shore_Cloud_Bank_20261126','/Separate_Scientist_Podium_20261126','/Waterfront_Discussion_20261126'):
 if not s.GetPrimAtPath(p):raise RuntimeError('Saved scene does not include expected current edit: '+p)
bridge.apply(s);combined.apply(s)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');w0=water.Get(0)[1]
bridgepos=s.GetPrimAtPath(str(bridge.BRIDGE)).GetAttribute('xformOp:translate');b0=bridgepos.Get(0)
marker=s.GetPrimAtPath(combined.GUIDE.AppendChild('WaterRiseIndicator_20261126')).GetAttribute('xformOp:translate')
fill=s.GetPrimAtPath(combined.METER.AppendChild('RiseFill')).GetAttribute('xformOp:scale')
for t in (0,160,320,480,640,800,960,1120,1240):
 rise=water.Get(t)[1]-w0
 assert (bridgepos.Get(t)-b0).GetLength()<1e-5
 assert abs(marker.Get(t)[1]-rise)<.001 and abs(fill.Get(t)[1]-max(.1,1.5*rise))<.02
if not s.GetRootLayer().Export(str(out)):raise RuntimeError('Could not export working copy.')
print('PARTIAL_COPY_BUILT',out,flush=True)
print('PASS bridge fixed and both indicators synchronized at water checkpoints; fog and people remain unfinished.',flush=True)
