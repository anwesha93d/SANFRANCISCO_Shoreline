from pxr import UsdGeom,UsdShade,Gf
exec(open('test_future_skater_hologram_lights_integration.py',encoding='utf-8').read())
import future_transparent_drone_screen_and_subtle_lights as update
water_keys=wa.GetTimeSamples();water_before=[wa.Get(t) for t in water_keys]
sk=s.GetPrimAtPath(update.SKATER).GetAttribute('xformOp:translate');sk_keys=sk.GetTimeSamples();sk_before=[sk.Get(t) for t in sk_keys]
paths=[]
for root in (update.DRONE,update.PATROL):
 for op in UsdGeom.Xformable(s.GetPrimAtPath(root)).GetOrderedXformOps():
  a=op.GetAttr();k=a.GetTimeSamples();paths.append((a,k,[a.Get(t) for t in k]))
update.apply(s)
assert wa.GetTimeSamples()==water_keys and [wa.Get(t) for t in water_keys]==water_before
assert sk.GetTimeSamples()==sk_keys and [sk.Get(t) for t in sk_keys]==sk_before
for a,k,v in paths:assert a.GetTimeSamples()==k and [a.Get(t) for t in k]==v
for path in (update.OLD_BLOB,update.OLD_ALERT):
 img=UsdGeom.Imageable(s.GetPrimAtPath(path));assert all(img.ComputeVisibility(t)=='invisible' for t in range(0,1241,10)),path
screen=UsdGeom.Imageable(s.GetPrimAtPath(update.MARK));assert screen.ComputeVisibility(0)=='invisible' and screen.ComputeVisibility(620)=='inherited' and screen.ComputeVisibility(920)=='invisible'
opacity=s.GetPrimAtPath(update.MARK+'/TransparentNavyGlass/Surface').GetAttribute('inputs:opacity');assert .20<opacity.Get(620)<.30 and 0<opacity.Get(830)<opacity.Get(620) and opacity.Get(900)<.01
assert s.GetPrimAtPath(update.MARK).GetCustomDataByKey('label')=='Significant Water Level Rise!'
panel=s.GetPrimAtPath(update.MARK+'/Panel');assert panel.GetAttribute('faceVertexCounts').Get()==[4]
camera=UsdGeom.Camera(s.GetPrimAtPath(update.CAMERA)).GetCamera(0);proj=camera.frustum.ComputeViewMatrix()*camera.frustum.ComputeProjectionMatrix()
for t in (600,620,680,740,800):
 for pt in panel.GetAttribute('points').Get(t):
  p=proj.Transform(Gf.Vec3d(pt));assert abs(p[0])<1 and abs(p[1])<1,('screen out of frame',t,p)
blink=update.MARK+'/SmallSynchronizedAmberLights';steady=update.MARK+'/SteadyAmberTrim'
for base in (update.DRONE,update.PATROL):
 for i in range(4):
  p=s.GetPrimAtPath(base+'/Blinking_Sensors_20261129/Lens_%d'%i);assert str(UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPath())==blink
  assert UsdGeom.Sphere(p).GetRadiusAttr().Get()<=4
for path in (update.DRONE+'/LightStrip',update.DRONE+'/ForwardSensor',update.DRONE+'/Futuristic_Upgrade_20261129/RotorAccent_0/Rim',update.PATROL+'/Left_Wing_Sensor',update.PATROL+'/Aerial_Upgrade_20261129/LiftPod_0/AmberRim'):
 assert str(UsdShade.MaterialBindingAPI(s.GetPrimAtPath(path)).ComputeBoundMaterial()[0].GetPath())==steady,path
for base in (update.DRONE,update.PATROL):
 for p in Usd.PrimRange(s.GetPrimAtPath(base)):
  if not p.IsA(UsdGeom.Gprim):continue
  m=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
  assert not m or str(m.GetPath())!=update.OLD_LIGHT,('old blinking material still attached',p.GetPath())
  if m and str(m.GetPath())==blink:assert '/Blinking_Sensors_20261129/Lens_' in str(p.GetPath()),('non-lens blinking',p.GetPath())
glow=s.GetPrimAtPath(blink+'/Surface').GetAttribute('inputs:emissiveColor');assert max(glow.Get(t)[0] for t in range(0,1241,5))-min(glow.Get(t)[0] for t in range(0,1241,5))>.4
assert not s.GetPrimAtPath(steady+'/Surface').GetAttribute('inputs:emissiveColor').GetTimeSamples()
try:update.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS translucent rectangular screen, rest/takeoff fade, small synchronized lamps, steady drone bodies and unchanged animations')
