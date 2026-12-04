import sys,os
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, Sdf, UsdGeom, UsdSkel
import update_five_continuous_walkers as m
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
s.Load(Sdf.Path('/Waterfront_Pedestrian_Preview'))
root=s.GetRootLayer();old=root.ExportToString()
water=s.GetAttributeAtPath('/World/Water.xformOp:translate')
water_before=[water.Get(t) for t in (0,160,528,1120,1240)]
plan=m.preflight(s)
fn=m._write_motion
def fail(*args):
 raise RuntimeError('injected stop')
m._write_motion=fail
try:
 m.apply(s,plan)
 raise AssertionError('Expected failure')
except RuntimeError as err:
 assert 'injected stop' in str(err), str(err)
assert root.ExportToString()==old
m._write_motion=fn
plan=m.preflight(s)
m.apply(s,plan)
assert s.GetEndTimeCode()==1240
assert [water.Get(t) for t in (0,160,528,1120,1240)]==water_before
for i,(name,route) in enumerate(zip(m.OLD+m.NEW,plan['routes'])):
 p=s.GetPrimAtPath(m.GROUP.AppendChild(name))
 assert p and UsdGeom.Imageable(p).ComputeVisibility()!='invisible'
 a=UsdSkel.Animation(s.GetPrimAtPath(p.GetPath().AppendChild('WalkAnimation')))
 assert a and len(a.GetJointsAttr().Get())==len(plan['clips'][m.SPEC[i]][2])
 xyz=p.GetAttribute('xformOp:translate')
 assert len(xyz.GetTimeSamples())==1241
 assert xyz.Get(0)[0]==xyz.Get(1240)[0] and xyz.Get(0)[2]==xyz.Get(1240)[2]
 r=a.GetRotationsAttr()
 assert r.Get(0)==r.Get(1240)
 print('PASS',name,route['name'],len(a.GetJointsAttr().Get()),'joints')
assert UsdGeom.Imageable(s.GetPrimAtPath(m.GROUP.AppendPath('Person_03_male/Character'))).ComputeVisibility()=='invisible'
print('PASS water unchanged, 5 walkers, continuous loop, injected failure restores exact layer; unsaved')
