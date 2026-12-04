import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
import floating_thermometer_fixed_level_gauge_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/Floating_Rise_Thermometer_20261126','/World/Water','/Separate_Scientist_Podium_20261126'):s.Load(p)
layer=s.GetRootLayer();before=layer.ExportToString();w=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');times=[t for t in range(0,1241,20)];oldwater=[w.Get(t) for t in times]
fill=s.GetPrimAtPath(m.METER.AppendChild('RiseFill')).GetAttribute('xformOp:scale');oldfill=[fill.Get(t) for t in times]
meter=s.GetPrimAtPath(m.METER);oldx=[UsdGeom.XformCache(t).GetLocalToWorldTransform(meter) for t in times]
m.apply(s)
assert oldwater==[w.Get(t) for t in times] and oldfill==[fill.Get(t) for t in times]
assert oldx==[UsdGeom.XformCache(t).GetLocalToWorldTransform(meter) for t in times]
base=m.bounds(s,m.WATER,0).GetMax()[1];f=s.GetPrimAtPath(m.ROOT.AppendChild('MovingFloat'));post=s.GetPrimAtPath(m.ROOT.AppendChild('AnchorPost'));post0=UsdGeom.XformCache(0).GetLocalToWorldTransform(post)
for t in times:
 surface=m.bounds(s,m.WATER,t).GetMax()[1];pos=UsdGeom.XformCache(t).GetLocalToWorldTransform(f).ExtractTranslation();assert abs(pos[1]-surface)<.02,(t,pos[1],surface)
 index=s.GetPrimAtPath(f.GetPath().AppendChild('Index'));index_height=UsdGeom.XformCache(t).GetLocalToWorldTransform(index).ExtractTranslation()[1];assert abs(index_height-surface)<.02,(t,index_height,surface)
 bb=m.bounds(s,f.GetPath().AppendChild('Float'),t);assert bb.GetMin()[1]<surface<bb.GetMax()[1],t
 assert UsdGeom.XformCache(t).GetLocalToWorldTransform(post)==post0
 h=fill.Get(t)[1];assert abs(float(h)/1.5-(surface-base))<.12,(t,h,surface-base)
for t in m.TICKS:
 assert s.GetPrimAtPath(m.ROOT.AppendChild('Tick_%d'%t)) and s.GetPrimAtPath(m.ROOT.AppendChild('Label_%d'%t))
 points=UsdGeom.BasisCurves(s.GetPrimAtPath(m.ROOT.AppendChild('Label_%d'%t))).GetPointsAttr().Get();assert max(p[0] for p in points)<23
shader=UsdShade.Shader(s.GetPrimAtPath(m.ROOT.AppendPath('Looks/FloatSignal/Surface')));color=shader.GetInput('diffuseColor');assert color.Get(0)[1]>color.Get(1120)[1]
print('PASS float intersects modeled surface and matches thermometer at 63 timeline points',flush=True)
print('PASS fixed staff, 0–150 cm ticks, yellow-to-orange color and unchanged water/thermometer',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate should fail')
assert layer.ImportFromString(before) and layer.ExportToString()==before
old=m.bounds
def fail(stage,path,t):
 if stage.GetPrimAtPath(m.ROOT):raise RuntimeError('injected late failure')
 return old(stage,path,t)
m.bounds=fail
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('expected a failure')
assert layer.ExportToString()==before
print('PASS duplicate guard and exact rollback',flush=True)
