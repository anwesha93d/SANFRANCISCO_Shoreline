import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
import move_background_for_depth as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for path in ['/World/Waterfront_Reference_Models','/World/Golden_Gate_Bridge_Connected','/World/FREE_Sandy_Rock_Hill','/SeaLevelDisplay_Installed','/SanFrancisco_City_Backdrop']:
 s.Load(Sdf.Path(path))
class V:pass
v=V();v.camera_path='/SyntheticTest';c=Gf.Camera();c.horizontalAperture=36;c.verticalAperture=20.25;c.focalLength=35
total=0
for x in (6000,):
 for z in (3000,):
  v.view=Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(x,650,z),Gf.Vec3d(0,180,2400),Gf.Vec3d(0,1,0));v.projection=c.frustum.ComputeProjectionMatrix()
  try:
   plan=m.preflight(s,v);before=s.GetRootLayer().ExportToString();oldcity=m._world(s,m.CITY);oldrock=m._world(s,m.ROCK)
   m.apply(s,plan)
   newcity=m._world(s,m.CITY);newrock=m._world(s,m.ROCK)
   dc=newcity.ExtractTranslation()-oldcity.ExtractTranslation();dr=newrock.ExtractTranslation()-oldrock.ExtractTranslation()
   assert (dc-dr).GetLength()<.002 and abs(dc[1])<.002
   assert Gf.Dot(dc,plan['view'].GetInverse().TransformDir(Gf.Vec3d(0,0,-1)))>0
   print('PASS',x,z,'DISTANCE',round(dc.GetLength(),1),'DELTA',tuple(round(a,1) for a in dc),'SIZES',plan['shrink'])
   assert s.GetRootLayer().ImportFromString(before) and s.GetRootLayer().ExportToString()==before
   total+=1
  except Exception as e: print('REFUSED',x,z,type(e).__name__,str(e))
print('PASSED',total)
