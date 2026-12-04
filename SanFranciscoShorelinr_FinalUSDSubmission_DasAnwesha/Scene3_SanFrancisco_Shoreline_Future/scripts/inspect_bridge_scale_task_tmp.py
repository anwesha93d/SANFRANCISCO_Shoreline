import os,sys
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',load=Usd.Stage.LoadNone)
s.Load('/World/Golden_Gate_Bridge_Connected')
paths=['/World/Golden_Gate_Bridge_Connected','/World/Golden_Gate_Bridge_Connected/BridgeGroundingSleeves','/World/Golden_Gate_Bridge_Connected/ActualBridgeRiseMarker','/Concept_GoldenGate_LeverLift/TowerLever_01','/Concept_GoldenGate_LeverLift/TowerLever_01/FixedSupport','/Concept_GoldenGate_LeverLift/TowerLever_01/SupportFoot','/Concept_GoldenGate_LeverLift/TowerLever_01/BridgeAttachment','/Concept_GoldenGate_LeverLift/TowerLever_02','/Concept_GoldenGate_LeverLift/BridgeGrounding','/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide','/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide/Post']
paths += ['/Concept_GoldenGate_LeverLift/BridgeGrounding/'+t+'_%02d'%i for t in ('FixedPier','UnderwaterFooting') for i in range(1,5)]
for path in paths:
 p=s.GetPrimAtPath(path)
 print('\n',path,'type',p.GetTypeName() if p else None)
 if not p: continue
 if UsdGeom.Xformable(p):print('ops',[(str(x.GetOpName()),str(x.Get(0)),len(x.GetAttr().GetTimeSamples())) for x in UsdGeom.Xformable(p).GetOrderedXformOps()])
 for n in ('height','radius','visibility'):
  a=p.GetAttribute(n)
  if a and a.Get() is not None:print(n,a.Get())
 print('world origin',UsdGeom.XformCache(0).GetLocalToWorldTransform(p).ExtractTranslation())
