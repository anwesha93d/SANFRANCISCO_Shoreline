import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path,Usd.Stage.LoadNone)
root=stage.GetRootLayer(); p=stage.GetPrimAtPath('/World/Water'); mesh=UsdGeom.Mesh(p)
for name in ('points','extent','faceVertexCounts','faceVertexIndices','primvars:st','xformOp:translate','xformOp:scale','visibility'):
 a=p.GetAttribute(name)
 if a:
  print(name, 'value', a.Get(), 'times', a.GetTimeSamples(), 'stack', [(str(s.layer.identifier),str(s.path)) for s in a.GetPropertyStack()])
print('material',UsdGeom.Imageable(p).ComputeVisibility())
