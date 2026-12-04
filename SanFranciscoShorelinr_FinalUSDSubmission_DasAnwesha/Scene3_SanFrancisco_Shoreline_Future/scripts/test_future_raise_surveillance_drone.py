from pxr import UsdGeom
exec(open('test_future_lab_robot_and_aerial_patrol.py',encoding='utf-8').read())
import future_raise_surveillance_drone as raise_drone
old=[move.Get(t) for t in move.GetTimeSamples()];times=move.GetTimeSamples()
raise_drone.apply(s)
assert move.GetTimeSamples()==times
for t,prior in zip(times,old):
 now=move.Get(t)
 assert abs(now[0]-prior[0])<1e-5 and abs(now[1]-prior[1]-100)<1e-5 and abs(now[2]-prior[2])<1e-5
assert wa.GetTimeSamples()==keys and [wa.Get(t) for t in keys]==saved
try:raise_drone.apply(s)
except RuntimeError as e:assert 'already' in str(e)
else:raise AssertionError('Repeat guard failed')
print('PASS 1 metre height increase across timeline; route, timing and water preserved')
