import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
import connect_distant_shore_20261123 as m
import preview_skyline_farther as previous
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for path in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(path))
p=s.GetPrimAtPath('/Waterfront_Highlight_Camera');c=UsdGeom.Camera(p).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
class View: pass
v=View();v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
for earlier in (False,True):
 if earlier:previous.apply(s,previous.preflight(s,v))
 before=s.GetRootLayer().ExportToString()
 plan=m.preflight(s,v)
 print('Connection width m',plan['width']/100,'range m',min(x[3] for x in plan['selected'])/100,max(x[3] for x in plan['selected'])/100,'prior preview',earlier,flush=True)
 m.apply(s,plan)
 prim=s.GetPrimAtPath(m.NEW);mesh=UsdGeom.Mesh(prim)
 bb=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(prim).ComputeAlignedRange()
 for target in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models'):
  t=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(target)).ComputeAlignedRange()
  overlap=all(bb.GetMin()[i]<=t.GetMax()[i] and t.GetMin()[i]<=bb.GetMax()[i] for i in range(3))
  print('BOUNDS',target,'overlap',overlap, 'transition',bb,'target',t,flush=True)
 assert mesh.GetPointsAttr().Get() and mesh.GetFaceVertexIndicesAttr().Get()
 assert plan['helper']._snapshot(s)==plan['snapshot']
 try:m.preflight(s,v);raise AssertionError('Duplicate not blocked')
 except RuntimeError:pass
 m.rollback(s,plan);assert s.GetRootLayer().ExportToString()==before
 print('PASS current transformed geometry, animation preservation, duplicate guard, and exact rollback',flush=True)
