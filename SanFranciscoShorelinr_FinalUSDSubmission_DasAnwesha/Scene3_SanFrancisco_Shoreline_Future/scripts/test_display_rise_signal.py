import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
import display_rise_signal as m

source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone);s.Load(m.DISPLAY);s.Load('/World/Waterfront_Reference_Models')
class View: pass
view=View();c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=20.25;c.focalLength=35
view.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(4500,650,3000),Gf.Vec3d(0,180,2400),Gf.Vec3d(0,1,0));view.projection=c.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer();before=root.ExportToString();plan=m.preflight(s,view);old=plan['old']
m.apply(s,plan)
assert abs(plan['scale'].Get()[0]-old[0]*plan['factor'])<1e-6
c=s.GetPrimAtPath(m.SIGNAL.AppendPath('SignalMaterial/Surface')).GetAttribute('inputs:diffuseColor')
assert c.Get(0)[0]<c.Get(0)[2] and c.Get(1120)[0]>c.Get(1120)[2] and c.Get(1120)==c.Get(1240)
try:m.preflight(s,view);raise AssertionError('duplicate not rejected')
except RuntimeError:pass
m.rollback(s,plan)
assert root.ExportToString()==before
print('PASS width, signal colors, hold, existing keys, duplicate guard and exact rollback')
