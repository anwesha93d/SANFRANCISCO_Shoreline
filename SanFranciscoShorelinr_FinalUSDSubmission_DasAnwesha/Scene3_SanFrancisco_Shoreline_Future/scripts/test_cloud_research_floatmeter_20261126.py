import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade
import preview_cloud_research_floatmeter_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Waterfront_Pedestrian_Preview'):s.Load(Sdf.Path(p))
root=s.GetRootLayer();before=root.ExportToString();p=m.preflight(s)
m.apply(s,p)
assert s.GetPrimAtPath(m.PODIUM) and s.GetPrimAtPath(m.METER) and s.GetPrimAtPath(m.CROWD)
assert not s.GetPrimAtPath(m.PODIUM.AppendPath('Deck/Landing'))
assert len(s.GetPrimAtPath(m.CLOUD).GetChildren())==10
for i in range(9):
 mesh=UsdGeom.Mesh(s.GetPrimAtPath(m.CLOUD.AppendPath('Drift_%02d/CloudShape'%i)))
 assert len(mesh.GetPointsAttr().Get())==41 and len(mesh.GetFaceVertexCountsAttr().Get())==40
g=m.METER.AppendChild('Calibrated_Rise_Thermometer');assert s.GetPrimAtPath(g)
f=UsdGeom.Xformable(s.GetPrimAtPath(g.AppendChild('RiseFill')));a=[o.GetAttr() for o in f.GetOrderedXformOps() if o.GetOpType()==UsdGeom.XformOp.TypeScale][0]
for t,r in p['samples']:assert abs(a.Get(t)[1]-max(.1,1.5*r))<.02
co=s.GetPrimAtPath(g.AppendPath('Looks/RiseCyan/Surface')).GetAttribute('inputs:diffuseColor')
assert co.Get(0)[1]>co.Get(1240)[1]+.3
assert abs(p['screen'].Get(0)[0]+285)<.01
assert len(s.GetPrimAtPath(m.CROWD).GetChildren())==2
assert len(s.GetPrimAtPath(m.PODIUM).GetChild('Researcher_Male').GetChildren())>0
for path in (m.PODIUM,m.METER,m.CROWD,m.DISPLAY.AppendChild('Body')):
 b=m._bounds(s,path);print('NEW BOUNDS',path,b.GetMin(),b.GetMax(),flush=True)
camera=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0)
view=camera.frustum.ComputeViewMatrix();projection=camera.frustum.ComputeProjectionMatrix()
for path in (m.PODIUM,m.METER,m.CROWD,m.DISPLAY.AppendChild('Body')):
 b=m._bounds(s,path);a,b2=b.GetMin(),b.GetMax();xy=[]
 for x in (a[0],b2[0]):
  for y in (a[1],b2[1]):
   for z in (a[2],b2[2]):
    q=Gf.Vec4d(x,y,z,1)*view*projection
    if q[3]>0:xy.append((q[0]/q[3],q[1]/q[3]))
 print('SCREEN BOUNDS',path,min(x[0] for x in xy),max(x[0] for x in xy),min(x[1] for x in xy),max(x[1] for x in xy),flush=True)
for t in (0,310,620,930,1120,1240):
 screen=m._bounds(s,m.DISPLAY.AppendChild('Body'),t)
 for sex in ('Male','Female'):
  observer=m._bounds(s,m.CROWD.AppendChild('Observer_'+sex),t)
  for name in ('Person_01_male','Person_02_female','Person_03_male','Person_04_female','Person_05_female'):
   path=Sdf.Path('/Waterfront_Pedestrian_Preview').AppendChild(name)
   if not s.GetPrimAtPath(path):continue
   b=m._bounds(s,path,t)
   if all(observer.GetMin()[k]<b.GetMax()[k] and b.GetMin()[k]<observer.GetMax()[k] for k in range(3)):print('WARNING observer overlaps animated walker',sex,name,t,flush=True)
   if all(screen.GetMin()[k]<b.GetMax()[k] and b.GetMin()[k]<screen.GetMax()[k] for k in range(3)):print('WARNING screen overlaps animated walker',name,t,flush=True)
print('PASS cloud shapes, independent podium, screen position, two observers, calibrated floating meter and colour progression',flush=True)
m.rollback(s,p);assert root.ExportToString()==before
print('PASS exact rollback',flush=True)
UsdGeom.Xform.Define(s,m.MIST);UsdGeom.Xform.Define(s,m.OLDDECK)
source=s.GetPrimAtPath(m.SHADER).GetAttribute('info:mdl:sourceAsset')
source.Set(Sdf.AssetPath(str(Path(__file__).resolve().parent/'Water_Gentle_Reflection_20261124.mdl').replace('\\','/')))
before=root.ExportToString();p=m.preflight(s);m.apply(s,p)
assert UsdGeom.Imageable(s.GetPrimAtPath(m.MIST)).ComputeVisibility()==UsdGeom.Tokens.invisible
assert UsdGeom.Imageable(s.GetPrimAtPath(m.OLDDECK)).ComputeVisibility()==UsdGeom.Tokens.invisible
assert source.Get().path.lower().endswith('/water_ocean_material_reference.mdl')
m.rollback(s,p);assert root.ExportToString()==before
print('PASS previous rectangular mist/deck hidden and reflective water restored, exact rollback',flush=True)
