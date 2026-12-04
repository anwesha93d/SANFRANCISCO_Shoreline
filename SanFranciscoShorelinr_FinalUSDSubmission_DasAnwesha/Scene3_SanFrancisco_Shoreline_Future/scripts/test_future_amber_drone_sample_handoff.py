import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
if not s.GetPrimAtPath('/Future_Robot_Flight_And_Lights_20261128'):
 raise RuntimeError('The saved scene must contain the previous robot flight animation for this test.')
import future_amber_drone_sample_handoff as handoff
w=s.GetPrimAtPath(handoff.WATER).GetAttribute('xformOp:translate');wk=w.GetTimeSamples();wv=[w.Get(t) for t in wk]
d=s.GetPrimAtPath(handoff.DRONE);da=d.GetAttribute('xformOp:translate');dk=da.GetTimeSamples();dv=[da.Get(t) for t in dk]
rig=s.GetPrimAtPath(handoff.RIG).GetAttribute('xformOp:translate');start=rig.Get(0);finish=rig.Get(1240)
handoff.apply(s)
assert w.GetTimeSamples()==wk and [w.Get(t) for t in wk]==wv
for t,old in zip(dk,dv):
 new=da.Get(t);assert abs(new[0]-old[0])<.001 and abs(new[1]-old[1])<.001
assert (da.Get(0)-dv[dk.index(0)]).GetLength()<.001 and (da.Get(1240)-dv[dk.index(1240)]).GetLength()<.001
assert (rig.Get(0)-start).GetLength()<.001 and (rig.Get(1240)-finish).GetLength()<.001
for path in (handoff.PREV+'/WaterScan',handoff.PREV+'/Hand_Probe',handoff.MANTA+'/ScanPulse'):
 img=UsdGeom.Imageable(s.GetPrimAtPath(path))
 for t in range(0,1241,5):assert img.ComputeVisibility(t)=='invisible',(path,t)
for t in range(525,756,10):
 c=UsdGeom.XformCache(t);wrist=c.GetLocalToWorldTransform(s.GetPrimAtPath(handoff.WRIST)).ExtractTranslation();port=c.GetLocalToWorldTransform(d).Transform(Gf.Vec3d(0,34,0))
 assert abs(wrist[0]-port[0]-150)<1 and abs(wrist[2]-port[2])<1,(t,wrist,port)
for t in range(520,751,10):
 bounds=UsdGeom.BBoxCache(t,['default','render','proxy']);a=bounds.ComputeWorldBound(s.GetPrimAtPath(handoff.BODY)).ComputeAlignedRange();b=bounds.ComputeWorldBound(d).ComputeAlignedRange()
 assert not all(a.GetMin()[i]<=b.GetMax()[i] and b.GetMin()[i]<=a.GetMax()[i] for i in range(3)),('robot intersects drone',t)
v=s.GetPrimAtPath(handoff.MARK+'/SampleVial');vp=v.GetAttribute('xformOp:translate');vis=UsdGeom.Imageable(v).GetVisibilityAttr()
assert vis.Get(0)=='invisible' and vis.Get(620)=='inherited' and vis.Get(1200)=='inherited'
for t in (730,800,900,1150):
 c=UsdGeom.XformCache(t);wrist=c.GetLocalToWorldTransform(s.GetPrimAtPath(handoff.WRIST)).ExtractTranslation();vial=vp.Get(t)
 assert (Gf.Vec3d(vial)-(wrist+Gf.Vec3d(0,-18,0))).GetLength()<1,(t,wrist,vial)
fill=s.GetPrimAtPath(handoff.MARK+'/SampleVial/Water').GetAttribute('xformOp:scale')
assert fill.Get(590)[1]<.5 and fill.Get(680)[1]>.99
dronecolor=s.GetPrimAtPath(handoff.PREV+'/DroneStatus/Surface').GetAttribute('inputs:diffuseColor')
for t in range(0,1241,5):
 c=dronecolor.Get(t);assert c[0]>c[2]*2 and c[1]>c[2],(t,c)
jet=s.GetPrimAtPath(handoff.PREV+'/RobotThrusters/Surface').GetAttribute('inputs:diffuseColor').Get()
assert jet[0]>.9 and jet[2]<.1
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);projection=cam.frustum.ComputeViewMatrix()*cam.frustum.ComputeProjectionMatrix()
for t in range(0,1241,20):
 xyz=UsdGeom.XformCache(t).GetLocalToWorldTransform(s.GetPrimAtPath(handoff.RIG)).Transform(Gf.Vec3d(0,0,1));p=projection.Transform(xyz)
 assert abs(p[0])<.95 and abs(p[1])<.95,(t,p)
for t in range(520,751,10):
 xyz=UsdGeom.XformCache(t).GetLocalToWorldTransform(d).ExtractTranslation();p=projection.Transform(xyz)
 assert abs(p[0])<.95 and abs(p[1])<.95,('drone out of frame',t,p)
try:handoff.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('Repeat guard failed')
print('PASS warm colors, old circles hidden, safe handoff distance, sample fill and carry, camera framing and preserved water')
