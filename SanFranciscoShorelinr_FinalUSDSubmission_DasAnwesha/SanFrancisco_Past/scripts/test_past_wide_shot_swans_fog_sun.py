import importlib.util
from pathlib import Path
from pxr import Usd,UsdGeom
def load(p,n):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
base=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past');first=load('past_cinematic_sun_swans_fog.py','first');first.ASSETS=base/'assets/rigged_swan';m=load('past_wide_shot_swans_fog_sun.py','wide');m.HELPER=Path('past_cinematic_sun_swans_fog.py').resolve()
class Settings:
 def __init__(self):self.d={}
 def get(self,k):return self.d.get(k)
 def set(self,k,v):self.d[k]=v
 def destroy_item(self,k):self.d.pop(k,None)
s=Usd.Stage.Open(str(base/'SanFrancisco_Past.usd'));settings=Settings();clear=first.apply(s,settings)
if clear:clear.Set(False)
timeline=(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond());w=s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader').GetAttribute('inputs:water_tint').Get();clear=m.apply(s,settings);assert clear.Get();clear.Set(False)
assert timeline==(s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())
assert w==s.GetPrimAtPath(m.OCEAN+'/Looks/Ocean/Shader').GetAttribute('inputs:water_tint').Get()
for n in ('WalkingSwan','WaterSwan'):
 model=s.GetPrimAtPath(m.SWANS+'/'+n+'/Model');assert model.GetAttribute('xformOp:scale').Get()[0]==150
walk=s.GetPrimAtPath(m.SWANS+'/WalkingSwan').GetAttribute('xformOp:translate');v=[walk.Get(t) for t in walk.GetTimeSamples()];print('PATH Y',min(a[1] for a in v),max(a[1] for a in v),'max jump',max(abs(a[1]-b[1]) for a,b in zip(v,v[1:])))
assert max(abs(a[1]-b[1]) for a,b in zip(v,v[1:]))<8.1
for i in range(1,5):
 a=s.GetPrimAtPath(m.WILD+'/Gull_%d'%i).GetAttribute('xformOp:translate');v=[a.Get(t) for t in a.GetTimeSamples()];assert (v[0]-v[-1]).GetLength()<1e-4;print('BIRD',i,round(min(p[1] for p in v),2))
 wing=s.GetPrimAtPath(m.WILD+'/Gull_%d/Wing_Left'%i).GetAttribute('xformOp:rotateX:flight');assert abs(wing.Get(0)-wing.Get(400))<1e-5
 heading=s.GetPrimAtPath(m.WILD+'/Gull_%d'%i).GetAttribute('xformOp:rotateY');vals=[heading.Get(t) for t in heading.GetTimeSamples()];assert all(abs(a-b)<180 for a,b in zip(vals,vals[1:]))
anim=next(p for p in Usd.PrimRange(s.GetPrimAtPath(m.SWANS+'/WalkingSwan/Model')) if p.GetTypeName()=='SkelAnimation');ra=anim.GetAttribute('rotations');assert all(abs((a-b).GetReal())<1e-4 and (a.GetImaginary()-b.GetImaginary()).GetLength()<1e-4 for a,b in zip(ra.Get(0),ra.Get(400)))
flow=s.GetPrimAtPath(m.FLOW).GetAttribute('xformOp:translate').Get();print('FOG POSITION',flow,'ACTIVE',sum(s.GetPrimAtPath(m.FLOW+'/Bank_%02d'%i).GetAttribute('enabled').Get() for i in range(9)))
assert s.GetPrimAtPath('/Environment/Sky').GetAttribute('xformOp:rotateXYZ').Get(0)!=s.GetPrimAtPath('/Environment/Sky').GetAttribute('xformOp:rotateXYZ').Get(400)
m.apply(s,settings);print('PASS wide shot swans fog birds and sun')
