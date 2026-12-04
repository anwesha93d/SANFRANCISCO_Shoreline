"""Tune the existing shoreline Flow bank; never save the open stage.

The existing GPU simulation remains live, not cached. After applying, allow
it to warm while paused before playing from frame zero. A cold restart or
offline render may require pre-roll; frame-zero fog is not guaranteed.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT=Sdf.Path('/Shoreline_Flow_Fog_20261126')
BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
ROCK=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
CAMERA=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
MARK=ROOT.AppendChild('WarmShorelineTune_20261126')

def _required(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene element: '+str(path))
 return p

def _box(stage,path):
 b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(_required(stage,path)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b

def _set(stage,path,name,value):
 a=_required(stage,path).GetAttribute(name)
 if not a:raise RuntimeError('Missing Flow property '+str(path)+'.'+name)
 if a.GetTimeSamples():raise RuntimeError('Flow property already animated: '+str(path)+'.'+name)
 if not a.Set(value):raise RuntimeError('Cannot set Flow property '+name)

def _visible_shore_range(stage):
 city,rock=_box(stage,CITY),_box(stage,ROCK)
 zmin=min(city.GetMin()[2],rock.GetMin()[2]);zmax=max(city.GetMax()[2],rock.GetMax()[2])
 if zmax-zmin<1000:raise RuntimeError('Unexpected shoreline geometry.')
 root=UsdGeom.XformCache(0).GetLocalToWorldTransform(_required(stage,ROOT)).ExtractTranslation()
 cam=UsdGeom.Camera(_required(stage,CAMERA)).GetCamera(0);view=cam.frustum.ComputeViewMatrix();proj=cam.frustum.ComputeProjectionMatrix()
 visible=[]
 for i in range(401):
  z=zmin+(zmax-zmin)*i/400.;q=Gf.Vec4d(root[0],root[1],z,1)*view*proj
  if q[3]>0 and -1.08<=q[0]/q[3]<=1.08:visible.append(z)
 if len(visible)<2:raise RuntimeError('Shoreline is outside the presentation camera.')
 return max(zmin,min(visible)-500.),min(zmax,max(visible)+500.)

def apply(stage,settings):
 if not stage or not settings:raise RuntimeError('Open the Flow-enabled waterfront scene.')
 layer=stage.GetRootLayer()
 if layer!=stage.GetEditTarget().GetLayer() or not layer.permissionToEdit:raise RuntimeError('Set the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('This fog tuning is already applied.')
 if not settings.get('/rtx/flow/enabled'):raise RuntimeError('Enable Flow rendering and apply the original Flow bank first.')
 if settings.get('/rtx/fog/enabled') or settings.get('/rtx/raytracing/inscattering/enabled'):raise RuntimeError('Turn off global fog before tuning the localized bank.')
 for p in (ROOT,BRIDGE,CITY,ROCK,CAMERA):_required(stage,p)
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up scene in centimeters.')
 original=[]
 for i in range(5):
  p=_required(stage,ROOT.AppendChild('Bank_%02d'%i))
  if p.GetTypeName()!='FlowEmitterSphere':raise RuntimeError('The original Flow emitters differ.')
  original.append(p)
 for p in Usd.PrimRange(_required(stage,ROOT)):
  if p.GetPath().name.startswith('Bank_') and p.GetPath().name not in ['Bank_%02d'%i for i in range(5)]:raise RuntimeError('Unexpected extra fog emitter; no changes made.')
 flow_layer=original[0].GetAttribute('layer').Get()
 if flow_layer is None or any(p.GetAttribute('layer').Get()!=flow_layer for p in original):raise RuntimeError('Flow layer configuration differs.')
 z0,z1=_visible_shore_range(stage);span=z1-z0
 count=max(5,min(12,int(math.ceil(span/1200.))+1));step=span/(count-1);radius=max(850.,step*.68+100.)
 if radius>1400.:raise RuntimeError('Visible shoreline is too wide for a bounded Flow bank.')
 snapshot=layer.ExportToString()
 try:
  # Add only our own copies. Existing emitter positions remain recoverable via rollback.
  src=ROOT.AppendChild('Bank_00')
  for i in range(5,count):
   if not Sdf.CopySpec(layer,src,layer,ROOT.AppendChild('Bank_%02d'%i)):raise RuntimeError('Could not extend the Flow bank.')
  for i in range(count):
   p=ROOT.AppendChild('Bank_%02d'%i)
   for name,value in (('position',Gf.Vec3f(0,65*math.sin(i*1.8),z0+i*step)),('radius',float(radius)),('smoke',.34),('velocity',Gf.Vec3f(0,0,50.)),('layer',int(flow_layer))):_set(stage,p,name,value)
  sim=ROOT.AppendChild('flowSimulate');_set(stage,sim,'simulateWhenPaused',True);_set(stage,sim,'densityCellSize',100.)
  cloud=ROOT.AppendPath('flowRender/rayMarch/cloud')
  for name,value in (('densityMultiplier',.33),('volumeBaseColor',Gf.Vec3f(.96,.85,.69)),('ambientColor',Gf.Vec3f(.64,.59,.50))):_set(stage,cloud,name,value)
  UsdGeom.Scope.Define(stage,MARK)
  if any(not _required(stage,ROOT.AppendChild('Bank_%02d'%i)).GetAttribute('enabled').Get() for i in range(count)):raise RuntimeError('A Flow emitter is disabled.')
  if any(_required(stage,ROOT.AppendChild('Bank_%02d'%i)).GetAttribute('layer').Get()!=flow_layer for i in range(count)):raise RuntimeError('Flow emitters are not isolated.')
  print('Tuned',count,'Flow emitters across visible shoreline; warmer color, denser flow and paused warm-up enabled. Stage not saved.')
  print('Allow the fog to warm while paused, then play. Live Flow is not baked and may need pre-roll after stopping or reopening.')
 except Exception:
  if not layer.ImportFromString(snapshot) or layer.ExportToString()!=snapshot:raise RuntimeError('Rollback failed; do not save the scene.')
  raise

if __name__=='__main__':
 import carb.settings,omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
