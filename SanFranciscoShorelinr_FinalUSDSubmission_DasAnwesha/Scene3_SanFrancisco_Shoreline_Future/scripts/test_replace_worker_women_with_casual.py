import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdSkel
import replace_worker_women_with_casual as m
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path);root=s.GetRootLayer();before=root.ExportToString()
paths=[m.GROUP.AppendChild(name) for name in m.NAMES]
route_before=[[(s.GetPrimAtPath(path).GetAttribute('xformOp:translate').Get(t),
                s.GetPrimAtPath(path).GetAttribute('xformOp:rotateY').Get(t)) for t in range(1241)] for path in paths]
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
water_before=[water.Get(t) for t in range(1241)]
p=m.preflight(s)
old=m._materials;calls=[0]
def fail(*args):
 calls[0]+=1
 if calls[0]==2:raise RuntimeError('injected failure')
 return old(*args)
m._materials=fail
try:
 m.apply(s,p);raise AssertionError('Missing injected failure')
except RuntimeError as e:assert 'injected failure' in str(e),str(e)
finally:m._materials=old
assert root.ExportToString()==before,'Rollback was not exact'
p=m.preflight(s);m.apply(s,p)
for person_index,name in enumerate(m.NAMES):
 person=s.GetPrimAtPath(m.GROUP.AppendChild(name))
 assert UsdGeom.Imageable(person.GetChild('Character')).ComputeVisibility(0)=='invisible'
 actor=person.GetChild('CasualCharacter');assert actor and UsdGeom.Imageable(actor).ComputeVisibility(0)!='invisible'
 skels=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)];assert len(skels)==1
 assert UsdSkel.BindingAPI(skels[0]).GetAnimationSourceRel().GetTargets()==[person.GetPath().AppendChild('WalkAnimation')]
 mesh=next(p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh))
 assert mesh.GetChild('CasualJacket')
 tr=person.GetAttribute('xformOp:translate');yaw=person.GetAttribute('xformOp:rotateY')
 for t,(oldpos,oldyaw) in enumerate(route_before[person_index]):
  pos=tr.Get(t)
  assert abs(pos[0]-oldpos[0])<1e-6 and abs(pos[2]-oldpos[2])<1e-6
  assert yaw.Get(t)==oldyaw
  assert abs(pos[1]-oldpos[1])<20
assert s.GetEndTimeCode()==1240
assert [water.Get(t) for t in range(1241)]==water_before
assert root.ImportFromString(before) and root.ExportToString()==before
print('PASS: two casual figures; hidden workers; skin-preserving wardrobe; original routes and rollback; scene not saved.')
