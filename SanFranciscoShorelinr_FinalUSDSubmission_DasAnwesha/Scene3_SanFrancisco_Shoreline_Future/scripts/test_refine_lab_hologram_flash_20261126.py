import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
import future_research_lab_open_scene_20261126 as first
import research_lab_holograms_connector_20261126 as second
import refine_lab_hologram_flash_20261126 as fix
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(first.LAB):first.apply(s)
if not s.GetPrimAtPath(second.HOLO):second.build(s)
layer=s.GetRootLayer();before=layer.ExportToString();water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');samples=[water.Get(t) for t in (0,160,320,640,1120,1240)]
marker=s.GetPrimAtPath(fix.LAB.AppendChild('ScenarioMarker')).GetAttribute('xformOp:translate');times=marker.GetTimeSamples();oldmarker={t:marker.Get(t) for t in times}
graph=UsdGeom.BasisCurves(s.GetPrimAtPath(fix.LAB.AppendChild('ProjectionCurve'))).GetPointsAttr();oldgraph=list(graph.Get())
fog=s.GetPrimAtPath('/Shoreline_Flow_Fog_20261126');fog_before=[(str(p.GetPath()),p.GetTypeName()) for p in Usd.PrimRange(fog)] if fog else []
fix.apply(s)
for t in times:
 a=oldmarker[t];b=marker.Get(t)
 assert abs(a[0]-b[0])<.001 and abs(a[1]-b[1])<.001 and abs(fix.remap(a[2])-b[2])<.001
for a,b in zip(oldgraph,graph.Get()):assert abs(a[0]-b[0])<.001 and abs(a[1]-b[1])<.001 and abs(fix.remap(a[2])-b[2])<.001
for t in range(0,1241,20):fix.assert_clear(s,t)
print('PASS projected graph, label, and marker clear the globe at 63 timeline frames',flush=True)
shader=UsdShade.Shader(s.GetPrimAtPath(fix.MARK.AppendPath('GlobeGlow/Surface')));em=shader.GetInput('emissiveColor');opacity=shader.GetInput('opacity')
assert len(em.GetAttr().GetTimeSamples())>100 and max(opacity.Get(t) for t in (0,30,60))-.01>min(opacity.Get(t) for t in (0,30,60))
assert UsdShade.MaterialBindingAPI(s.GetPrimAtPath(fix.GRID)).ComputeBoundMaterial()[0].GetPath()==fix.MARK.AppendChild('GlobeGlow')
assert [water.Get(t) for t in (0,160,320,640,1120,1240)]==samples
assert ([(str(p.GetPath()),p.GetTypeName()) for p in Usd.PrimRange(fog)] if fog else [])==fog_before
print('PASS animated dedicated hologram material, scenario timing, water and fog preserved',flush=True)
try:fix.apply(s)
except RuntimeError:pass
else:raise AssertionError('duplicate run not rejected')
assert layer.ImportFromString(before) and layer.ExportToString()==before
original=fix.assert_clear
def fail(stage,t):raise RuntimeError('injected late failure')
fix.assert_clear=fail
try:fix.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('late failure not raised')
assert layer.ExportToString()==before
print('PASS duplicate protection and exact rollback',flush=True)
