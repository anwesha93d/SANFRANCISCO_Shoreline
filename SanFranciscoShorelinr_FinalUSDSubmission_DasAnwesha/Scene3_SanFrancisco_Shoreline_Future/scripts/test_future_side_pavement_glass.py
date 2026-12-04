import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import future_side_pavement_glass as glass
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
w=s.GetPrimAtPath(glass.WATER).GetAttribute('xformOp:translate');times=w.GetTimeSamples();values=[w.Get(t) for t in times]
glass.apply(s)
assert times==w.GetTimeSamples() and values==[w.Get(t) for t in times]
for side in (0,1):
 g=UsdGeom.Mesh(s.GetPrimAtPath(glass.ROOT+'/Glass_%d'%side));f=UsdGeom.Mesh(s.GetPrimAtPath(glass.ROOT+'/Fill_%d'%side))
 assert len(g.GetPointsAttr().Get())==98
 bottom=g.GetPointsAttr().Get()[0][1];top=g.GetPointsAttr().Get()[1][1]
 for t in range(0,1241,10):
  pts=f.GetPointsAttr().Get(t);height=pts[1][1]-bottom
  assert bottom<pts[1][1]<top
  assert abs(height-(15+.5*(w.Get(t)[1]-values[0][1])))<.01
try:glass.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('Duplicate guard failed')
print('PASS: two curved edges, bounded synchronized fill, preserved water and duplicate guard')
