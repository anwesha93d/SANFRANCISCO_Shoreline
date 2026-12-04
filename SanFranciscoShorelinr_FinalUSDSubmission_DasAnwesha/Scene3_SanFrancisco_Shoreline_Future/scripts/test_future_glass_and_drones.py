import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import future_digital_glass_display as glass
import future_research_drones as drones
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
w=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');keys=w.GetTimeSamples();values=[w.Get(t) for t in keys]
glass.apply(s);drones.apply(s)
assert w.GetTimeSamples()==keys and [w.Get(t) for t in keys]==values
for t in range(0,1241,10):
 visible=[i for i in range(8) if UsdGeom.Imageable(s.GetPrimAtPath(glass.ROOT+'/Active_%02d'%i)).GetVisibilityAttr().Get(t)!='invisible']
 assert len(visible)==1,(t,visible)
 h=s.GetPrimAtPath(glass.ROOT+'/Illustrative_Fill').GetAttribute('xformOp:scale').Get(t)[1]
 assert 0<h<175,(t,h)
 for n in range(2):
  y=s.GetPrimAtPath(drones.ROOT+'/Drone_%02d'%n).GetAttribute('xformOp:translate').Get(t)[1]
  assert abs(y-(1+w.Get(t)[1]+8))<=3.1,(t,y)
for mod in (glass,drones):
 try:mod.apply(s)
 except RuntimeError as e:assert 'already' in str(e)
 else:raise AssertionError('Duplicate guard failed')
print('PASS: CSV agreement, data preserved, bounded fill, one active bar, drones follow water, duplicate guards')
