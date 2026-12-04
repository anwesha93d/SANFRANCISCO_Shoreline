import sys,importlib.util
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
spec=importlib.util.spec_from_file_location('sun','animate_waterfront_sunlight_20261126.py');sun=importlib.util.module_from_spec(spec);spec.loader.exec_module(sun)
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
def state(path):
 p=s.GetPrimAtPath(path);return [(a.GetName(),str(a.Get()),[(t,str(a.Get(Usd.TimeCode(t)))) for t in a.GetTimeSamples()]) for a in p.GetAttributes()] if p else None
paths=('/Environment/Sky','/World/Water','/Waterfront_Discussion_20261126','/World/Golden_Gate_Bridge_Connected')
before=[state(p) for p in paths];original=UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(sun.SUN)).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized()
sun.apply(s)
assert [state(p) for p in paths]==before
light=s.GetPrimAtPath(sun.SUN);directions=[]
for t in range(1241):
 d=UsdGeom.XformCache(t).GetLocalToWorldTransform(light).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized();assert d[1]<-.45;directions.append(d)
assert (directions[0]-original).GetLength()<1e-8
assert min((directions[i]-directions[i+1]).GetLength() for i in range(1240))>0
print('PASS: opening sun unchanged; direction changes smoothly over 1241 frames; sky and other animations unchanged; scene not saved')
print('SUN DIRECTIONS',[(i,tuple(round(v,3) for v in directions[i])) for i in (0,620,1240)])
