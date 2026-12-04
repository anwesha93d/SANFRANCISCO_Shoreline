import sys
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf,UsdGeom,UsdShade
import preview_clothing_variety as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
s.Load(Sdf.Path('/Waterfront_Pedestrian_Preview'))
before=s.GetRootLayer().ExportToString()
p=m.preflight(s,None)
print('PRECHECK',p['mesh'].GetPath(),p['material'].GetPath(),len(p['faces']))
orig={}
for path in ('/Waterfront_Pedestrian_Preview/Person_01_male','/Waterfront_Pedestrian_Preview/Person_03_male'):
 a=s.GetPrimAtPath(path).GetAttribute('xformOp:translate');orig[path]=[a.Get(t) for t in range(1241)]
m.apply(s,p)
for path,values in orig.items():
 a=s.GetPrimAtPath(path).GetAttribute('xformOp:translate'); assert [a.Get(t) for t in range(1241)]==values
assert UsdShade.MaterialBindingAPI(p['mesh']).ComputeBoundMaterial()[0].GetPath()==p['material'].GetPath()
try:m.preflight(s,None);raise AssertionError('Second application was accepted')
except RuntimeError:pass
m.rollback(s,p)
assert s.GetRootLayer().ExportToString()==before
print('PASS jacket subset, unchanged paths across 1241 frames, duplicate guard, exact rollback')
