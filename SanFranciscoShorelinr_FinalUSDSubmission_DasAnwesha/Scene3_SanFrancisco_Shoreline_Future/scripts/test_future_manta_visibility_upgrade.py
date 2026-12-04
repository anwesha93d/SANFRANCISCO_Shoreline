import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
import future_aerial_drone_and_manta as original
import future_manta_visibility_upgrade as update
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
stage=Usd.Stage.Open(source,Usd.Stage.LoadNone);stage.Load('/World/Waterfront_Reference_Models')
original.apply(stage)
water=stage.GetPrimAtPath(update.WATER).GetAttribute('xformOp:translate');ts=water.GetTimeSamples();vals=[water.Get(t) for t in ts]
drone=stage.GetPrimAtPath('/Future_Aerial_And_Manta_20261128/Survey_Drone');da=drone.GetAttribute('xformOp:translate');dk=da.GetTimeSamples();dv=[da.Get(t) for t in dk];dvis=UsdGeom.Imageable(drone).ComputeVisibility()
update.apply(stage)
assert water.GetTimeSamples()==ts and [water.Get(t) for t in ts]==vals
assert da.GetTimeSamples()==dk and [da.Get(t) for t in dk]==dv and UsdGeom.Imageable(drone).ComputeVisibility()==dvis
assert UsdGeom.Imageable(stage.GetPrimAtPath(update.OLD)).ComputeVisibility()=='invisible'
craft=stage.GetPrimAtPath(update.ROOT+'/Craft');pos=craft.GetAttribute('xformOp:translate');rot=craft.GetAttribute('xformOp:rotateY')
assert len(pos.GetTimeSamples())>200 and len(rot.GetTimeSamples())>200
for t in range(0,1241,5):
 p=pos.Get(t);surface=1+water.Get(t)[1]-vals[0][1];assert 10.5<=p[1]-surface<=13.5
 # Keep the vessel separate from the humanoid platform around 1850, 3800.
 assert ((p[0]-1850)**2+(p[2]-3800)**2)**.5>700
 assert 0<=abs(rot.Get(t))<=30
assert (pos.Get(0)-pos.Get(310)).GetLength()>90
assert (pos.Get(0)-pos.Get(1240)).GetLength()>100 # includes sea-level rise
vis=UsdGeom.Imageable(stage.GetPrimAtPath(update.ROOT+'/Craft/ScanPulse')).GetVisibilityAttr()
assert vis.Get(0)=='invisible' and vis.Get(620)=='inherited' and vis.Get(1240)=='invisible'
camera=UsdGeom.Camera(stage.GetPrimAtPath(update.CAMERA)).GetCamera(0);mat=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix()
for t in (0,310,620,930,1240):
 p=pos.Get(t);q=mat.Transform(Gf.Vec3d(p[0],p[1]+30,p[2]));assert abs(q[0])<.8 and abs(q[1])<.9,(t,q)
try:update.apply(stage)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('Repeat guard failed')
print('PASS: old manta hidden, flying drone and water unchanged, contrast geometry, waterline, motion, scan timing, full-view camera, duplicate guard')
