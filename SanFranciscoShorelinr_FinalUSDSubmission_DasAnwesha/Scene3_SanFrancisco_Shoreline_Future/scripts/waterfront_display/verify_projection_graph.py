import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
from pathlib import Path
folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display')
stage=Usd.Stage.CreateInMemory(); stage.SetTimeCodesPerSecond(60)
root=UsdGeom.Xform.Define(stage,'/Display').GetPrim()
assert root.GetReferences().AddReference(str(folder/'Sea_Level_2030_2100_Display_Graph.usdc'))
marker=stage.GetPrimAtPath('/Display/ProjectionGraph/Current').GetAttribute('xformOp:translate')
graph=stage.GetPrimAtPath('/Display/ProjectionGraph/Progress').GetAttribute('points')
trend=stage.GetPrimAtPath('/Display/ProjectionGraph/Trajectory').GetAttribute('points').Get()
assert len(trend)==8
for frame,rise in [(0,0),(200,18.288),(350,44.196),(700,134.112)]:
    expected_x=-45+97*frame/700
    expected_y=94+118*rise/150
    m=marker.Get(frame)
    assert abs(m[0]-expected_x)<0.0001 and abs(m[1]-expected_y)<0.0001,(frame,m)
    for p in graph.Get(frame):
        assert p[0] <= expected_x+0.0001
    print('frame',frame,'rise cm',rise,'marker',m)
assert abs(trend[-1][1]-(94+118*134.112/150))<0.0001
assert stage.GetPrimAtPath('/Display/GaugeRise').GetAttribute('xformOp:scale').Get(700)[1] > 181
print('VALID: referenced graph, cursor, full trajectory, existing gauge.')
