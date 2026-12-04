import sys, importlib.util
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Sdf, Usd
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
original=Sdf.Layer.FindOrOpen(src); layer=Sdf.Layer.CreateAnonymous('bridge-test.usda');layer.TransferContent(original)
stage=Usd.Stage.Open(layer,load=Usd.Stage.LoadNone)
bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
asset=r'C:/Users/anwes/OneDrive/Desktop/SanFranciscoShoreline/Scene3_SanFrancisco_Shoreline_Future/assets/Golden_Gate_Bridge_Connected.usda'
bridge.GetPayloads().SetPayloads([Sdf.Payload(asset)])
stage.Load('/World/Golden_Gate_Bridge_Connected')
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\bridge_grounding_module.py'
spec=importlib.util.spec_from_file_location('bridgeground',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
before=layer.ExportToString();plan=m.preflight(stage);m.apply(stage,plan)
assert stage.GetPrimAtPath(m.FIXED.AppendChild('FixedPier_01'));assert stage.GetPrimAtPath(m.MOVING.AppendChild('RisingSleeve_04'))
try: m.preflight(stage);raise AssertionError('repeat not caught')
except RuntimeError: pass
m.rollback(stage,plan)
assert layer.ExportToString()==before, 'exact root layer rollback failed'
print('PASS: supports, contact and sleeve overlap, replay guard, exact root rollback')
