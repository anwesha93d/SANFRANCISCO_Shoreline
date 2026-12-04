import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.append(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
from pxr import Gf, Sdf, Usd
from extend_water_camera_right import extend_water
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
src=Usd.Stage.Open(p,Usd.Stage.LoadNone)
layer=Sdf.Layer.CreateAnonymous('water_user_copy.usda')
layer.TransferContent(src.GetRootLayer())
stage=Usd.Stage.Open(layer,Usd.Stage.LoadNone)
water=stage.GetPrimAtPath('/World/Water')
print('Saved water scale:',water.GetAttribute('xformOp:scale').Get())
try:
    extend_water(stage,Gf.Vec3d(.6,0,.8))
    print('PASS saved-stage copy')
except RuntimeError as e:
    print('Saved-stage guard:',e)
