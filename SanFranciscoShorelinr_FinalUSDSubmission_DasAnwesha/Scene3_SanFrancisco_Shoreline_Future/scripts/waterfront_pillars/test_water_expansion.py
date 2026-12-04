import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
from pxr import Sdf, Usd, UsdGeom
from expand_water_safely import expand_water

source=Sdf.Layer.FindOrOpen(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
assert source
root=Sdf.Layer.CreateAnonymous('water_test.usda')
root.TransferContent(source)
stage=Usd.Stage.Open(root,Usd.Stage.LoadNone)
w=stage.GetPrimAtPath('/World/Water')
attr=w.GetAttribute('xformOp:translate')
scale=w.GetAttribute('xformOp:scale')
times=attr.GetTimeSamples()
old=[attr.Get(t) for t in times]
display=stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
display_before=display.GetAttribute('xformOp:translate:displayPlacement').GetTimeSamples()
expand_water(stage)
assert tuple(scale.Get()) == (120.0,0.02,100.0)
for t,value in zip(times,old):
    new=attr.Get(t)
    assert abs(new[1]-value[1])<1e-9 and abs(new[2]-value[2]-2500)<1e-9
assert display.GetAttribute('xformOp:translate:displayPlacement').GetTimeSamples()==display_before
try:
    expand_water(stage)
except RuntimeError as e:
    assert 'already applied' in str(e)
else:
    raise AssertionError('repeat guard failed')
print('PASS: 8 original sea-level values, near edge, width/depth, display, and repeat guard')
