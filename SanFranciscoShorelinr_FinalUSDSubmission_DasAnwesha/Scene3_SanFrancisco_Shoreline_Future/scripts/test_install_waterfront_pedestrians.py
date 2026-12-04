import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel,Sdf
import speed_up_waterfront_guarded as fast
import install_waterfront_pedestrians as m

path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path)
if stage.GetEndTimeCode()==1520:
 plan=fast.preflight(stage);fast.apply(stage,plan)
before=stage.GetRootLayer().ExportToString()
plan=m.preflight(stage)
old_ground=m._ground_at; calls=[0]
def fail_ground(ground,phase):
 calls[0]+=1
 if calls[0]==100:raise RuntimeError('injected installation failure')
 return old_ground(ground,phase)
m._ground_at=fail_ground
try:
 m.apply(stage,plan)
 raise AssertionError('failure injection was not triggered')
except RuntimeError as e:assert 'injected installation failure' in str(e)
finally:m._ground_at=old_ground
assert stage.GetRootLayer().ExportToString()==before
plan=m.preflight(stage);m.apply(stage,plan)
assert stage.GetEndTimeCode()==1240
for route in plan['routes']:
 phases=m._segments(route)
 for t in range(1,1240):
  if not route['walking'][t] and not route['walking'][t-1]:
   assert abs(phases[t]-phases[t-1])<1e-6
  if not route['walking'][t] and route['walking'][t-1]:
   assert min(abs(phases[t]),abs(phases[t]-15.5),abs(phases[t]-31.))<1e-5
for i,sex in enumerate(('male','female','male'),1):
 p=stage.GetPrimAtPath('/Waterfront_Pedestrian_Preview/Person_%02d_%s'%(i,sex))
 assert p and len(p.GetAttribute('xformOp:translate').GetTimeSamples())==1241
 anim=stage.GetPrimAtPath(p.GetPath().AppendChild('WalkAnimation'))
 assert len(anim.GetAttribute('rotations').GetTimeSamples())>=621
 skels=[x for x in Usd.PrimRange(p) if x.IsA(UsdSkel.Skeleton)]; assert len(skels)==1
 assert UsdSkel.BindingAPI(skels[0]).GetAnimationSourceRel().GetTargets()==[anim.GetPath()]
 for t in (0,300,600,900,1240):
  assert len(anim.GetAttribute('rotations').Get(Usd.TimeCode(t)))==len(skels[0].GetAttribute('joints').Get())
try:m.preflight(stage);raise AssertionError('Duplicate preview not guarded')
except RuntimeError:pass
assert stage.GetRootLayer().ImportFromString(before)
assert stage.GetRootLayer().ExportToString()==before
print('PASS: 3 references, skel bindings, 1241 route frames, duplicates, exact layer restoration; stage not saved')
