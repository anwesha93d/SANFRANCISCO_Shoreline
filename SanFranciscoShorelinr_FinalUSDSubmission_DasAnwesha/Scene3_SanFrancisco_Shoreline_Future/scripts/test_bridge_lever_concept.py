import sys, types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Usd,UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone)
s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected').Load()
omni=types.ModuleType('omni');usd=types.ModuleType('omni.usd')
usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:s)
omni.usd=usd;sys.modules['omni']=omni;sys.modules['omni.usd']=usd
code=open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_concept_bridge_levers.py',encoding='utf8').read()
exec(compile(code,'install_concept_bridge_levers.py','exec'),{'__name__':'__main__'})
for t in (0,20,200,660,1400,1520):
 cache=UsdGeom.XformCache(Usd.TimeCode(t))
 bridge=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
 for i in (1,2):
  ap=f'/Concept_GoldenGate_LeverLift/TowerLever_{i:02}'
  beam=s.GetPrimAtPath(ap+'/LeverBeam');pin=s.GetPrimAtPath(ap+'/LoadJoint')
  boom_endpoint=cache.GetLocalToWorldTransform(beam).Transform(Gf.Vec3d(0,0,.5))
  loadpoint=cache.GetLocalToWorldTransform(pin).ExtractTranslation()
  assert (boom_endpoint-loadpoint).GetLength()<.001,(t,boom_endpoint,loadpoint)
  w=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate').Get(t)[1]
  y=cache.GetLocalToWorldTransform(bridge).ExtractTranslation()[1]
  assert abs(y-w)<.001,(t,y,w)
 print('PASS frame',t,'bridge y',round(y,3))
max_drift=0.0
for t in range(1521):
 cache=UsdGeom.XformCache(Usd.TimeCode(t))
 beam=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_01/LeverBeam')
 pin=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_01/LoadJoint')
 drift=(cache.GetLocalToWorldTransform(beam).Transform(Gf.Vec3d(0,0,.5))-cache.GetLocalToWorldTransform(pin).ExtractTranslation()).GetLength()
 max_drift=max(drift,max_drift)
assert max_drift < .02, max_drift
print('max beam/pin interpolation drift (cm):',max_drift)
from pxr import Sdf
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\BridgeLever_2100_Preview.usda'
dst=Usd.Stage.CreateNew(out)
UsdGeom.SetStageUpAxis(dst,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(dst,.01)
UsdGeom.Xform.Define(dst,'/World').AddTranslateOp().Set(Gf.Vec3d(0,0,757.9301))
Sdf.CopySpec(s.GetRootLayer(),'/World/Golden_Gate_Bridge_Connected',dst.GetRootLayer(),'/World/Golden_Gate_Bridge_Connected')
Sdf.CopySpec(s.GetRootLayer(),'/Concept_GoldenGate_LeverLift',dst.GetRootLayer(),'/Concept_GoldenGate_LeverLift')
bridge=dst.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
bridge.GetPayloads().SetPayloads([Sdf.Payload(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\Golden_Gate_Bridge_Connected.usda')])
for p in dst.Traverse():
 for attr in p.GetAttributes():
  tt=attr.GetTimeSamples()
  if tt:
   val=attr.Get(Usd.TimeCode(1520))
   attr.Set(val)
   for t in tt: attr.ClearAtTime(Usd.TimeCode(t))
dst.GetRootLayer().Save()
print('Preview stage:',out)
print('All lever geometry / bridge movement checks passed; stage not saved.')
