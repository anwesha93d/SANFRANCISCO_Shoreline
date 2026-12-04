"""Brighten the existing Flow bank and allow it to warm while stopped/paused.

This does not bake a cache or guarantee a fully formed first frame after a
cold open. It does not change global fog, lighting, water, or save the stage.
"""
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT=Sdf.Path('/Shoreline_Flow_Fog_20261126')
SIM=ROOT.AppendChild('flowSimulate')
CLOUD=ROOT.AppendPath('flowRender/rayMarch/cloud')
MARK=ROOT.AppendChild('WhiteWarmStart_20261126')

def _prim(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required Flow component missing: '+str(path))
 return p

def apply(stage,settings):
 if not stage or not settings:raise RuntimeError('Open the waterfront stage first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Choose the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('This white fog adjustment is already applied.')
 if not settings.get('/rtx/flow/enabled'):raise RuntimeError('Flow rendering must be enabled.')
 if settings.get('/rtx/fog/enabled') or settings.get('/rtx/raytracing/inscattering/enabled'):raise RuntimeError('Disable global fog to preserve foreground color.')
 root=_prim(stage,ROOT);sim=_prim(stage,SIM);cloud=_prim(stage,CLOUD)
 emitters=[p for p in root.GetChildren() if p.GetName().startswith('Bank_') and p.GetTypeName()=='FlowEmitterSphere']
 if len(emitters)<5:raise RuntimeError('The existing shoreline Flow bank is incomplete.')
 for emitter in emitters:
  a=emitter.GetAttribute('enabled')
  if not a or not a.Get() or a.GetTimeSamples():raise RuntimeError('An emitter is disabled or has animated enablement; no edits made.')
 if not cloud.GetAttribute('enableCloudMode') or not cloud.GetAttribute('enableCloudMode').Get():raise RuntimeError('The Flow cloud renderer is not active.')
 changes=[(sim,'simulateWhenPaused',True),(sim,'forceSimulate',True),
          (cloud,'volumeBaseColor',Gf.Vec3f(1.0,1.0,.98)),
          (cloud,'ambientColor',Gf.Vec3f(.88,.90,.92)),
          (cloud,'ambientMultiplier',1.15),
          (cloud,'volumeColorMultiplier',1.0),
          (cloud,'attenuationMultiplier',Gf.Vec3f(.65,.65,.65))]
 for p,name,value in changes:
  a=p.GetAttribute(name)
  if not a:raise RuntimeError('Missing Flow property '+str(p.GetPath())+'.'+name)
  if a.GetTimeSamples():raise RuntimeError('Flow property already animated: '+name)
 before=layer.ExportToString()
 try:
  for p,name,value in changes:
   if not p.GetAttribute(name).Set(value):raise RuntimeError('Could not set '+name)
  UsdGeom.Scope.Define(stage,MARK)
  if any(not p.GetAttribute('enabled').Get() for p in emitters):raise RuntimeError('An emitter became disabled.')
  if not sim.GetAttribute('forceSimulate').Get() or not sim.GetAttribute('simulateWhenPaused').Get():raise RuntimeError('Paused warm-up is unavailable.')
  print('Whiter Flow fog applied; simulation continues while paused. Wait for warm-up before playing. Scene not saved.')
  print('Live Flow is not baked: a cold open or reset can still require pre-roll before frame zero.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Rollback failed; do not save the stage.')
  raise

if __name__=='__main__':
 import carb.settings,omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage(),carb.settings.get_settings())
