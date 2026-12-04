import importlib.util
from pxr import Usd,UsdGeom,UsdShade
spec=importlib.util.spec_from_file_location('o','past_realistic_ocean.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\SanFrancisco_Past.usd');world=s.GetPrimAtPath('/World');paths=[str(p.GetPath()) for p in world.GetChildren()];poses={str(p.GetPath()):str(UsdGeom.XformCache(0).GetLocalToWorldTransform(p)) for p in world.GetChildren()}
timeline=(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
m.apply(s)
assert paths==[str(p.GetPath()) for p in world.GetChildren()]
assert poses=={str(p.GetPath()):str(UsdGeom.XformCache(0).GetLocalToWorldTransform(p)) for p in world.GetChildren()}
assert timeline==(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
water=s.GetPrimAtPath(m.ROOT+'/Water');b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange();print('WATER BOUNDS',b)
assert b.GetSize()[0]>=29999 and b.GetSize()[2]>=29999 and -90<b.GetMax()[1]<-60
assert UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0].GetPath()==m.ROOT+'/Looks/Ocean'
material=UsdShade.Material(s.GetPrimAtPath(m.ROOT+'/Looks/Ocean'));print('OUTPUTS',[(o.GetFullName(),o.GetAttr().GetConnections()) for o in material.GetOutputs()]);assert any(o.GetAttr().GetConnections() for o in material.GetOutputs())
shader=UsdShade.Shader(s.GetPrimAtPath(m.ROOT+'/Looks/Ocean/Shader'));assert shader.GetInput('waves_strength').Get()==.35 or abs(shader.GetInput('waves_strength').Get()-.35)<1e-5
assert len(shader.GetInput('level_progressive_v_motion').GetAttr().GetTimeSamples())==17
m.apply(s);print('PASS: matching ocean, visible landscapes, timeline and landscape poses unchanged')
