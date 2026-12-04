import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel
import future_research_lab_open_scene_20261126 as m
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(scene,Usd.Stage.LoadNone)
for path in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126','/SeaLevelDisplay_Installed','/Floating_Rise_Thermometer_20261126','/Shoreline_Flow_Fog_20261126'):s.Load(Sdf.Path(path))
layer=s.GetRootLayer();before=layer.ExportToString();water=s.GetPrimAtPath(m.WATER).GetAttribute('xformOp:translate');priorwater={t:water.Get(t) for t in m.FRAMES}
people=[]
for name in ('Male','Female'):
 anim=UsdSkel.Animation(s.GetPrimAtPath(m.PODIUM.AppendPath('Researcher_'+name+'/StandingPose')))
 attrs=[anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()]
 people.append([(a.GetTimeSamples(),[a.Get(t) for t in (0,320,640,960,1240)]) for a in attrs])
fog=s.GetPrimAtPath('/Shoreline_Flow_Fog_20261126');fog_count=len(list(Usd.PrimRange(fog))) if fog else 0
m.apply(s)
assert all(water.Get(t)==v for t,v in priorwater.items())
for j,name in enumerate(('Male','Female')):
 anim=UsdSkel.Animation(s.GetPrimAtPath(m.PODIUM.AppendPath('Researcher_'+name+'/StandingPose')))
 attrs=[anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()]
 assert people[j]==[(a.GetTimeSamples(),[a.Get(t) for t in (0,320,640,960,1240)]) for a in attrs]
assert (len(list(Usd.PrimRange(fog))) if fog else 0)==fog_count
for t in m.FRAMES:
 surface=m._bounds(s,m.WATER,t).GetMax()[1]
 for i in (0,1):
  b=m._bounds(s,m.PODIUM.AppendPath('Deck/Float_%d'%i),t)
  assert b.GetMin()[1]<=surface-20 and b.GetMax()[1]>surface+20
 dot=s.GetPrimAtPath(m.LAB.AppendChild('ScenarioMarker')).GetAttribute('xformOp:translate')
 assert dot.Get(t) is not None
yaw=s.GetPrimAtPath(m.PODIUM).GetAttribute('xformOp:rotateY:workFacingWaterfront').Get()
cache=UsdGeom.XformCache(0);pos=cache.GetLocalToWorldTransform(s.GetPrimAtPath(m.PODIUM)).ExtractTranslation();eye=cache.GetLocalToWorldTransform(s.GetPrimAtPath(m.CAMERA)).ExtractTranslation();v=eye-pos;v[1]=0;v.Normalize()
forward=Gf.Rotation(Gf.Vec3d(0,1,0),yaw).TransformDir(Gf.Vec3d(1,0,0));assert forward*v>.99
cam=UsdGeom.Camera(s.GetPrimAtPath(m.CAMERA)).GetCamera(0);view=cam.frustum.ComputeViewMatrix();proj=cam.frustum.ComputeProjectionMatrix()
title_prim=s.GetPrimAtPath(m.LAB.AppendChild('Title'));title_points=UsdGeom.BasisCurves(title_prim).GetPointsAttr().Get();title_xf=UsdGeom.XformCache(0).GetLocalToWorldTransform(title_prim)
def screenx(p):
 q=Gf.Vec4d(p[0],p[1],p[2],1)*view*proj
 assert q[3]>0
 return q[0]/q[3]
print('READ_DIR',screenx(title_xf.Transform(Gf.Vec3d(*title_points[0]))),screenx(title_xf.Transform(Gf.Vec3d(*title_points[-1]))),flush=True)
assert screenx(title_xf.Transform(Gf.Vec3d(*title_points[0])))<screenx(title_xf.Transform(Gf.Vec3d(*title_points[-1]))),'Title is mirrored'
lab_xf=UsdGeom.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(m.LAB));dot=s.GetPrimAtPath(m.LAB.AppendChild('ScenarioMarker')).GetAttribute('xformOp:translate')
assert screenx(lab_xf.Transform(dot.Get(0)))<screenx(lab_xf.Transform(dot.Get(1120))),'Scenario graph progresses backwards'
def screen(path):
 b=m._bounds(s,path,0);lo,hi=b.GetMin(),b.GetMax();pts=[]
 for x in (lo[0],hi[0]):
  for y in (lo[1],hi[1]):
   for z in (lo[2],hi[2]):
    q=Gf.Vec4d(x,y,z,1)*view*proj
    if q[3]>0:pts.append((q[0]/q[3],q[1]/q[3]))
 assert pts
 return (min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts))
for name in ('DataWall','SideConsole','ScenarioMarker'):
 bounds=screen(m.LAB.AppendChild(name));assert -1<bounds[0]<bounds[1]<1 and -1<bounds[2]<bounds[3]<1,(name,bounds)
 print('CAMERA',name,tuple(round(x,3) for x in bounds),flush=True)
console=m._bounds(s,m.LAB.AppendChild('SideConsole'),0)
for name in ('Male','Female'):
 b=m._bounds(s,m.PODIUM.AppendChild('Researcher_'+name),0)
 assert not all(console.GetMin()[i]<b.GetMax()[i] and b.GetMin()[i]<console.GetMax()[i] for i in range(3)),name
print('PASS pontoon contact across timeline, camera orientation, projected lab props, character animation, fog and water preserved',flush=True)
try:m.apply(s)
except RuntimeError:pass
else:raise AssertionError('Duplicate application should fail')
assert layer.ImportFromString(before) and layer.ExportToString()==before
print('PASS exact restoration',flush=True)
old_bounds=m._bounds
def injected(stage,path,t):
 if stage.GetPrimAtPath(m.LAB) and path==m.WATER:raise RuntimeError('injected late failure')
 return old_bounds(stage,path,t)
m._bounds=injected
try:m.apply(s)
except RuntimeError as e:assert 'injected late failure' in str(e)
else:raise AssertionError('Expected late failure')
assert layer.ExportToString()==before
print('PASS transactional rollback after a late failure',flush=True)
