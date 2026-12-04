import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom
import bridge_impact_indicator as mod
src=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
original=Sdf.Layer.FindOrOpen(src)
layer=Sdf.Layer.CreateAnonymous('bridge-test.usda')
layer.TransferContent(original)
stage=Usd.Stage.Open(layer,load=Usd.Stage.LoadNone)
bridge=stage.GetPrimAtPath(str(mod.BRIDGE))
bridge.GetPayloads().SetPayloads([Sdf.Payload('C:/Users/anwes/OneDrive/Desktop/SanFranciscoShoreline/Scene3_SanFrancisco_Shoreline_Future/assets/Golden_Gate_Bridge_Connected.usda')])
stage.Load(str(mod.BRIDGE))
class V:
    view=Gf.Matrix4d(1)
    projection=Gf.Matrix4d(1)
before=layer.ExportToString()
plan=mod.preflight(stage,V())
mod.apply(stage,plan)
for t in (0,660,1400,1520):
    world=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(stage.GetPrimAtPath(mod.MARKER)).ExtractTranslation()
    print('Frame',t,'indicator height',round(world[1]-plan['base_y'],3))
mod.rollback(stage,plan)
assert before==layer.ExportToString(), 'Rollback did not restore root layer'
print('PASS: animation preserved, rollback exact')
