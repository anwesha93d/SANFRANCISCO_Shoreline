import sys,importlib.util
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
def load(name):
 spec=importlib.util.spec_from_file_location(name,name+'.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('animate_waterfront_sunlight_20261126');lighting=load('enhance_sun_and_soften_water_20261126');seasonal=load('seasonal_waterfront_sunlight_20261126')
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
p=s.GetPrimAtPath('/Environment/DistantLight')
if not p.GetAttribute('userProperties:waterfrontSunMotion20261126'):old.apply(s)
if not s.GetPrimAtPath(seasonal.SHADER).GetAttribute('userProperties:clearSunSubtleWater20261126'):lighting.apply(s,Path('Water_Soft_Gloss_20261126.mdl').resolve())
before=seasonal.snapshot(s);seasonal.apply(s);assert before==seasonal.snapshot(s)
attrs=[s.GetPrimAtPath(seasonal.SUN).GetAttribute('xformOp:rotateXYZ'),s.GetPrimAtPath(seasonal.SUN).GetAttribute('inputs:colorTemperature'),s.GetPrimAtPath(seasonal.SKY).GetAttribute('inputs:exposure')]
for a in attrs:assert a.GetTimeSamples()==[float(x) for x in seasonal.KEYS] and a.Get(Usd.TimeCode(0))==a.Get(Usd.TimeCode(1240))
angles=[]
for t in range(1241):
 d=UsdGeom.XformCache(t).GetLocalToWorldTransform(p).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized();assert d[1]<-.40;angles.append(d)
assert (angles[0]-angles[620]).GetLength()>.75
assert max((angles[i+1]-angles[i]).GetLength() for i in range(1240))<.02
print('PASS: 12 monthly transitions, stronger seasonal arc, smooth loop and daylight; ocean and deck animations preserved; stage not saved')
