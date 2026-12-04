"""Rework the currently open *partial working* waterfront scene.

No stage is saved and no USD copy is created. The project standing clips are
illustrative character motion, not autonomous conversations or simulations.
The renderer fog settings are session-wide, not embedded in the USD. Its
appearance and performance need visual review in RTX Real-Time 2.0.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel

FOLDER=Path(__file__).resolve().parent
METER=Sdf.Path('/Floating_Rise_Thermometer_20261126')
PODIUM=Sdf.Path('/Separate_Scientist_Podium_20261126')
CROWD=Sdf.Path('/Waterfront_Discussion_20261126')
WATER=Sdf.Path('/World/Water')
BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
CLOUD=Sdf.Path('/Shore_Cloud_Bank_20261126')
CAMERA=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
MARK=Sdf.Path('/Waterfront_Rework_OpenScene_20261126')

def _module(name):
 path=FOLDER/(name+'.py')
 if not path.is_file():raise RuntimeError('Required project script is missing: '+str(path))
 spec=importlib.util.spec_from_file_location(name,str(path))
 if not spec or not spec.loader:raise RuntimeError('Cannot load '+str(path))
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def _get(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene object not found: '+str(path))
 return p

def _bounds(stage,path,t):
 box=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(_get(stage,path)).ComputeAlignedRange()
 if box.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return box

def _project(stage,path,t):
 camera=UsdGeom.Camera(_get(stage,CAMERA)).GetCamera(Usd.TimeCode(t));view=camera.frustum.ComputeViewMatrix();proj=camera.frustum.ComputeProjectionMatrix()
 b=_bounds(stage,path,t);lo,hi=b.GetMin(),b.GetMax();points=[]
 for x in (lo[0],hi[0]):
  for y in (lo[1],hi[1]):
   for z in (lo[2],hi[2]):
    q=Gf.Vec4d(x,y,z,1)*view*proj
    if q[3]>0:points.append((q[0]/q[3],q[1]/q[3]))
 if not points:raise RuntimeError('Object is behind the presentation camera: '+str(path))
 return (min(p[0] for p in points),max(p[0] for p in points),min(p[1] for p in points),max(p[1] for p in points))

def apply(stage,settings):
 if not stage or not settings:raise RuntimeError('An open scene and RTX settings are required.')
 root=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Choose the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('This rework has already been applied.')
 if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('This is not the expected Y-up waterfront timeline.')
 for path in (METER,PODIUM,CROWD,WATER,BRIDGE,CLOUD,CAMERA,CITY):_get(stage,path)
 if not stage.GetPrimAtPath('/Combined_Water_Gauges_Working_20261126'):raise RuntimeError('Open the partial working scene shown in the screenshot.')
 meter=_get(stage,METER);move=meter.GetAttribute('xformOp:translate')
 if not move or not move.GetTimeSamples():raise RuntimeError('Floating meter animation is missing.')
 if any(op.GetName()=='xformOp:scale:reworkSize' for op in UsdGeom.Xformable(meter).GetOrderedXformOps()):raise RuntimeError('Meter has already been adjusted.')
 motion=_module('waterfront_natural_motion_working_20261126')
 bridge=_get(stage,BRIDGE).GetAttribute('xformOp:translate');water=_get(stage,WATER).GetAttribute('xformOp:translate')
 if not bridge or not water:raise RuntimeError('Bridge or water animation missing.')
 snapshot=root.ExportToString();old_settings={};keys=[]
 try:
  UsdGeom.Scope.Define(stage,MARK)
  # The meter remains on the water and follows every existing rise key.
  samples={t:move.Get(Usd.TimeCode(t)) for t in move.GetTimeSamples()};default=move.Get()
  for t,v in samples.items():move.Set(type(v)(v[0],v[1],v[2]+650.),Usd.TimeCode(t))
  if default is not None:move.Set(type(default)(default[0],default[1],default[2]+650.))
  UsdGeom.Xformable(meter).AddScaleOp(opSuffix='reworkSize').Set(Gf.Vec3f(.72))
  # User chose a fixed bridge; hide the old fictional lifting assemblies.
  b0=bridge.Get(0)
  for t in sorted(set(bridge.GetTimeSamples())|set(water.GetTimeSamples())|{0.,1240.}):bridge.Set(b0,Usd.TimeCode(t))
  for path in ('/Concept_GoldenGate_LeverLift/TowerLever_01','/Concept_GoldenGate_LeverLift/TowerLever_02','/World/Golden_Gate_Bridge_Connected/ActualBridgeRiseMarker',str(CLOUD)):
   p=stage.GetPrimAtPath(path)
   if p:UsdGeom.Imageable(p).MakeInvisible()
  # Existing 2030-relative guide is retained as a water-rise indicator.
  motion.apply(stage)
  for t in (0,320,640,960,1240):
   mb,pb=_project(stage,METER,t),_project(stage,PODIUM,t)
   if mb[1]>pb[0] and pb[1]>mb[0] and mb[3]>pb[2] and pb[3]>mb[2]:raise RuntimeError('The meter overlaps the research platform in the presentation camera at frame '+str(t))
   if mb[1]<-1 or mb[0]>1 or mb[3]<-1 or mb[2]>1:raise RuntimeError('Meter is outside the presentation camera at frame '+str(t))
   if (bridge.Get(t)-b0).GetLength()>.001:raise RuntimeError('Bridge position is not fixed.')
  # These are application settings, not USD-authored fog. They are restored on
  # failure, and can require adjustment in a different renderer or camera view.
  camera=UsdGeom.XformCache(0).GetLocalToWorldTransform(_get(stage,CAMERA)).ExtractTranslation()
  city=_bounds(stage,CITY,0).GetMidpoint();distance=(city-camera).GetLength()
  fogstart=max(1000.,distance*.45);fogend=max(fogstart+1000.,distance*.95)
  values={'/rtx/fog/enabled':True,'/rtx/fog/fogZup/enabled':False,'/rtx/fog/fogStartDist':float(fogstart),'/rtx/fog/fogEndDist':float(fogend),'/rtx/fog/fogDistanceDensity':0.9,'/rtx/fog/fogHeightDensity':0.12,'/rtx/fog/fogHeightFalloff':0.25,'/rtx/fog/fogStartHeight':5.0}
  for key,value in values.items():
   old_settings[key]=settings.get(key);keys.append(key);settings.set(key,value)
  for key,value in values.items():
   actual=settings.get(key)
   if actual is None or (isinstance(value,bool) and bool(actual)!=value) or (not isinstance(value,bool) and abs(float(actual)-value)>.1):raise RuntimeError('Could not set renderer fog: '+key)
  print('Scene rework applied without saving: meter moved and reduced, bridge fixed, old lever geometry and polygon fog hidden, existing standing clips applied.')
  print('RTX simple fog is a session-level approximation, not flowing clouds; character clips are illustrative, not autonomous work or conversation. Review visually before saving.')
 except Exception:
  for key in reversed(keys):
   old=old_settings[key]
   try:
    if old is None:settings.destroy_item(key)
    else:settings.set(key,old)
   except Exception:pass
  if not root.ImportFromString(snapshot) or root.ExportToString()!=snapshot:raise RuntimeError('Could not restore scene. Do not save; reopen the scene.')
  raise

if __name__=='__main__':
 import carb.settings,omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
 apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
