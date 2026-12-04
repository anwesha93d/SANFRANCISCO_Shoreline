from pxr import UsdGeom,UsdSkel,UsdShade,Gf,Sdf,UsdUtils
exec(open('test_future_sidewalk_riders_and_drone_alert.py',encoding='utf-8').read())
import future_fix_skater_and_water_hologram as fix
skater=s.GetPrimAtPath(fix.SKATER);move=skater.GetAttribute('xformOp:translate');times=move.GetTimeSamples();old=[move.Get(t) for t in times]
pose=UsdSkel.Animation(s.GetPrimAtPath(fix.SKATER+'/Asset/Rig/Rig/RigAction'));old_pose=pose.GetRotationsAttr().Get(0)
fix.apply(s)
for t,v in zip(times,old):
 p=move.Get(t);assert abs(p[0]-v[0])<.001 and abs(p[2]-v[2])<.001
assert pose.GetRotationsAttr().Get(0)!=old_pose
rig=s.GetPrimAtPath(fix.SKATER+'/Asset/Rig').GetAttribute('xformOp:translate');assert abs(rig.Get(0)[2]-.005)<.001
sample=riders.sidewalk_sampler(s)
max_wheel_error=0.
for t in range(0,1241,20):
 p=move.Get(t);h=sum(sample(p[0]+dx,p[2]+dz) for dx in (-25,25) for dz in (-14,14))/4-.5
 assert abs(p[1]-h)<8,(t,p,h)
 cache=UsdGeom.XformCache(t)
 for j in range(2):
  for i in range(2):
   wheel=s.GetPrimAtPath(fix.SKATER+'/Asset/RollingWheel_%d_%d'%(j,i));center=cache.GetLocalToWorldTransform(wheel).ExtractTranslation();err=abs(center[1]-6-sample(center[0],center[2]));max_wheel_error=max(max_wheel_error,err)
assert max_wheel_error<10,('excessive skateboard wheel gap',max_wheel_error)
oldvis=UsdGeom.Imageable(s.GetPrimAtPath(fix.OLD_ALERT))
assert all(oldvis.ComputeVisibility(t)=='invisible' for t in range(0,1241,10))
blob=UsdGeom.Imageable(s.GetPrimAtPath(fix.MARK+'/WaterRiseBlob'));assert blob.ComputeVisibility(0)=='invisible' and blob.ComputeVisibility(620)=='inherited' and blob.ComputeVisibility(920)=='invisible'
opacity=s.GetPrimAtPath(fix.MARK+'/AlertLettering/Surface').GetAttribute('inputs:opacity')
assert opacity.Get(620)>.95 and 0<opacity.Get(830)<.9 and opacity.Get(900)<.01
assert s.GetPrimAtPath(fix.MARK).GetCustomDataByKey('label')=='Significant Water Level Rise!'
for path in (fix.DRONE+'/ForwardSensor',fix.DRONE+'/LightStrip'):
 assert str(UsdShade.MaterialBindingAPI(s.GetPrimAtPath(path)).ComputeBoundMaterial()[0].GetPath())==fix.MARK+'/SynchronizedDroneAmber'
em=s.GetPrimAtPath(fix.MARK+'/SynchronizedDroneAmber/Surface').GetAttribute('inputs:emissiveColor')
v=[em.Get(t) for t in range(0,1241,5)];assert max(x[0] for x in v)-min(x[0] for x in v)>.7
assert all(x[0]>x[1]>x[2] for x in v)
assert w.GetTimeSamples()==keys and [w.Get(t) for t in keys]==vals
assert survey.GetTimeSamples()==dk and [survey.Get(t) for t in dk]==dv
_,_,missing=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(fix.CLIP)));assert not missing,missing
try:fix.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('repeat guard failed')
print('PASS revised skater pose, wheel grounding, floating-phase hologram, dissolve and preserved water/drone animation')
