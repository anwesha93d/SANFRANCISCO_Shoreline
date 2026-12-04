import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/Floating_Rise_Thermometer_20261126','/World/Water','/Separate_Scientist_Podium_20261126'):s.Load(p)
paths=('/Floating_Rise_Thermometer_20261126','/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer','/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer/MainPanel','/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer/RiseFill','/Floating_Rise_Thermometer_20261126/FloatBase','/World/Water','/Waterfront_Full_View_Camera_20261123','/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide')
for path in paths:
 p=s.GetPrimAtPath(path)
 if not p:print('MISSING',path,flush=True);continue
 print('PRIM',path,'ops',[(str(o.GetOpName()),str(o.Get()),o.GetAttr().GetTimeSamples()[:3]) for o in UsdGeom.Xformable(p).GetOrderedXformOps()],flush=True)
 for t in (0,640,1120,1240):
  x=UsdGeom.XformCache(t).GetLocalToWorldTransform(p);b=UsdGeom.BBoxCache(t,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty():print('BOUNDS',path,t,tuple(round(v,2) for v in b.GetMin()),tuple(round(v,2) for v in b.GetMax()),'origin',tuple(round(v,2) for v in x.ExtractTranslation()),flush=True)
