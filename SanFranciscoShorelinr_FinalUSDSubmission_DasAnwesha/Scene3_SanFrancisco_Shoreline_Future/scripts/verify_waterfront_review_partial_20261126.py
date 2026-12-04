import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf,UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
if not s:raise RuntimeError('Working copy cannot be opened')
for p in ('/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/Concept_GoldenGate_LeverLift','/Floating_Rise_Thermometer_20261126','/Separate_Scientist_Podium_20261126'):s.Load(Sdf.Path(p))
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');w0=water.Get(0)[1]
bridge=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected').GetAttribute('xformOp:translate');b0=bridge.Get(0)
marker=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide/WaterRiseIndicator_20261126').GetAttribute('xformOp:translate')
fill=s.GetPrimAtPath('/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer/RiseFill').GetAttribute('xformOp:scale')
for t in (0,160,320,480,640,800,960,1120,1240):
 rise=water.Get(t)[1]-w0
 assert (bridge.Get(t)-b0).GetLength()<.001 and abs(marker.Get(t)[1]-rise)<.001 and abs(fill.Get(t)[1]-max(.1,1.5*rise))<.02
assert s.GetPrimAtPath('/Separate_Scientist_Podium_20261126/Researcher_Male/Character')
print('PASS_REOPENED_WORKING_COPY: bridge and indicators tested; visual review and other work remain',flush=True)
