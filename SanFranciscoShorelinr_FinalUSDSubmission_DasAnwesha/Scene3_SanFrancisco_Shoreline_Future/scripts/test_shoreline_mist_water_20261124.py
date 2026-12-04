import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,Sdf
import preview_shoreline_mist_water_20261124 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(p)
root=s.GetRootLayer();before=root.ExportToString();p=m.preflight(s)
assert max(p['xvals'])<p['bridge_minx']-1000
m.apply(s,p)
assert m._helper()._snapshot(s)==p['snapshot'] and m._shader_inputs(s)==p['inputs']
for i in range(3):
 layer=s.GetPrimAtPath(m.MIST.AppendChild('Layer_%d'%i))
 op=UsdGeom.Xformable(layer).GetOrderedXformOps()[0].GetAttr()
 assert abs(op.Get(0)[2]-op.Get(1240)[2])<1e-5 and abs(op.Get(310)[2]-op.Get(0)[2])>1
 assert op.Get(0)[0]<p['bridge_minx']-1000
 mesh=UsdGeom.Mesh(s.GetPrimAtPath(layer.GetPath().AppendChild('Sheet')))
 assert len(UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st').Get())==4
 assert UsdShade.MaterialBindingAPI(mesh.GetPrim()).ComputeBoundMaterial()[0]
tex=s.GetPrimAtPath(m.MIST.AppendPath('Looks/Mist/FogTexture')).GetAttribute('inputs:file').Get()
assert tex and tex.resolvedPath
assert p['asset'].Get().resolvedPath
try:m.preflight(s);raise AssertionError('Expected duplicate guard')
except RuntimeError as e:assert 'already present' in str(e)
m.rollback(s,p);assert root.ExportToString()==before
p=m.preflight(s);p['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,p);raise AssertionError('Expected injected failure')
except RuntimeError as e:assert 'changed unexpectedly' in str(e),str(e)
assert root.ExportToString()==before
print('PASS background-only looping textured mist, gentle MDL, preserved animation and exact failure rollback',flush=True)
