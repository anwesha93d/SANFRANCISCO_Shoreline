"""EXPERIMENTAL Flow fog candidate. NOT visually verified in Composer.

Creates a localized Flow smoke/cloud simulation behind the bridge. This is
an illustrative atmospheric effect, not a weather simulation. Does not save
the scene or enable global Simple Fog. Playback is needed to build density.
"""
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT=Sdf.Path('/Shoreline_Flow_Fog_20261126')
BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
CAMERA=Sdf.Path('/Waterfront_Full_View_Camera_20261123')

def _worldbox(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required prim missing: '+str(path))
 b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b

def _set(stage,path,name,value):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing Flow component '+str(path))
 a=p.GetAttribute(name)
 if not a or not a.Set(value):raise RuntimeError('Cannot set '+str(path)+'.'+name)

def apply(stage,settings,preset_path):
 if not stage or stage.GetPrimAtPath(ROOT):raise RuntimeError('Scene is missing or candidate already exists.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Set the root layer as edit target.')
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up centimeter scene.')
 if settings.get('/rtx/fog/enabled') or settings.get('/rtx/raytracing/inscattering/enabled'):raise RuntimeError('Disable global fog before testing localized Flow.')
 for p in (BRIDGE,CITY,CAMERA):
  if not stage.GetPrimAtPath(p):raise RuntimeError('Required waterfront object missing: '+str(p))
 preset=Sdf.Layer.FindOrOpen(str(preset_path))
 if not preset or not preset.GetPrimAtPath('/Fire'):raise RuntimeError('Flow Fire base preset is unavailable.')
 b=_worldbox(stage,BRIDGE);c=_worldbox(stage,CITY)
 # Between the existing bridge and city, at a low altitude over the water.
 bx=(b.GetMin()[0]+b.GetMax()[0])/2;cx=c.GetMax()[0]
 x=bx+0.55*(cx-bx);z0=max(b.GetMin()[2],c.GetMin()[2]);z1=min(b.GetMax()[2],c.GetMax()[2]+2200.)
 if z1-z0<1800 or abs(cx-bx)<600:raise RuntimeError('The expected background geometry is different; no changes made.')
 existing=[]
 for p in stage.TraverseAll():
  if p.GetTypeName().startswith('Flow'):
   a=p.GetAttribute('layer')
   if a and a.Get() is not None:existing.append(int(a.Get()))
 flow_layer=max([0]+existing)+1
 snapshot=layer.ExportToString();old={};changed=[]
 try:
  if not Sdf.CopySpec(preset,'/Fire',layer,ROOT):raise RuntimeError('Cannot create a local Flow system.')
  root=UsdGeom.Xformable(stage.GetPrimAtPath(ROOT));root.AddTranslateOp().Set(Gf.Vec3d(x,260.,0.))
  orig=ROOT.AppendChild('flowEmitterSphere')
  # Overlapping 3-D emitters produce a continuous bank while remaining away
  # from the foreground. Velocity drives flow along the shore during playback.
  names=['Bank_%02d'%i for i in range(5)]
  for name in names:
   if not Sdf.CopySpec(layer,orig,layer,ROOT.AppendChild(name)):raise RuntimeError('Cannot create Flow emitter '+name)
  stage.RemovePrim(orig)
  for i,name in enumerate(names):
   path=ROOT.AppendChild(name);z=z0+(z1-z0)*i/4
   for attr,val in (('position',Gf.Vec3f(0,40*math_sin(i),z)),('radius',700.),('radiusIsWorldSpace',True),('smoke',.28),('coupleRateSmoke',2.),('fuel',0.),('coupleRateFuel',0.),('temperature',0.),('coupleRateTemperature',0.),('burn',0.),('velocity',Gf.Vec3f(0,0,32.)),('coupleRateVelocity',1.5)):_set(stage,path,attr,val)
  for p in Usd.PrimRange(stage.GetPrimAtPath(ROOT)):
   a=p.GetAttribute('layer')
   if a and not a.Set(flow_layer):raise RuntimeError('Cannot isolate Flow layer.')
  sim=ROOT.AppendChild('flowSimulate');adv=sim.AppendChild('advection');smoke=adv.AppendChild('smoke')
  for p,name,value in ((sim,'densityCellSize',80.),(sim,'enableLowPrecisionDensity',True),(adv,'combustionEnabled',False),(adv,'buoyancyPerSmoke',0.),(adv,'buoyancyPerTemp',0.),(smoke,'fade',.08),(smoke,'damping',.05)):_set(stage,p,name,value)
  cloud=ROOT.AppendPath('flowRender/rayMarch/cloud')
  for name,value in (('enableCloudMode',True),('densityMultiplier',.28),('volumeBaseColor',Gf.Vec3f(.82,.86,.90)),('ambientColor',Gf.Vec3f(.55,.62,.70)),('volumeColorMultiplier',.75)):_set(stage,cloud,name,value)
  for key,value in (('/rtx/flow/enabled',True),('/rtx/flow/rayTracedReflectionsEnabled',False),('/rtx/flow/rayTracedTranslucencyEnabled',True)):
   old[key]=settings.get(key);changed.append(key);settings.set(key,value)
  print('EXPERIMENTAL Flow bank added. Play the timeline to develop the fog; no scene saved. RTX appearance is not yet verified.')
 except Exception:
  for key in reversed(changed):
   try:
    if old[key] is None:settings.destroy_item(key)
    else:settings.set(key,old[key])
   except Exception:pass
  if not layer.ImportFromString(snapshot) or layer.ExportToString()!=snapshot:raise RuntimeError('Rollback failed; do not save the scene.')
  raise

def math_sin(i):
 import math
 return math.sin(i*1.8)

if __name__=='__main__':
 import carb.settings,omni.usd,omni.timeline
 from omni.flowusd.scripts.commands import get_preset_url
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
 apply(omni.usd.get_context().get_stage(),carb.settings.get_settings(),get_preset_url('Fire'))
