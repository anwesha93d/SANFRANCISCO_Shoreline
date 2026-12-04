"""Animate the existing waterfront sun gently across the current timeline.

Run in the open USD Composer stage while playback is paused. The initial
lighting stays the same; sun direction then moves smoothly. Existing sky,
light intensity, water and other scene animation remain unchanged. No USD
file is saved by this script.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdLux

SUN=Sdf.Path('/Environment/DistantLight')
MARK='userProperties:waterfrontSunMotion20261126'

def apply(stage):
 if not stage:raise RuntimeError('Open the waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('Expected a Y-up waterfront scene.')
 start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode()
 if start!=0 or end!=1240 or abs(stage.GetTimeCodesPerSecond()-60)>1e-6:raise RuntimeError('Expected the waterfront timeline from 0 to 1240 at 60 fps.')
 sun=stage.GetPrimAtPath(SUN)
 if not sun or not sun.IsA(UsdLux.DistantLight):raise RuntimeError('The existing waterfront sun could not be found.')
 if UsdGeom.Imageable(sun).ComputeVisibility()==UsdGeom.Tokens.invisible:raise RuntimeError('The waterfront sun is hidden.')
 if sun.GetAttribute(MARK):raise RuntimeError('The sunlight animation is already present.')
 rot=sun.GetAttribute('xformOp:rotateXYZ')
 if not rot or rot.Get() is None or rot.GetTimeSamples():raise RuntimeError('The sunlight already has animation or an unexpected transform.')
 for spec in rot.GetPropertyStack():
  if spec.layer==stage.GetSessionLayer():raise RuntimeError('A session layer overrides the sun direction.')
 base=rot.Get()
 if (base-Gf.Vec3d(-105,0,0)).GetLength()>.01:raise RuntimeError('The sun position differs from the expected scene; no changes were made.')
 light_attrs=('inputs:intensity','inputs:exposure','inputs:color','inputs:colorTemperature','inputs:angle')
 old_lighting={n:(sun.GetAttribute(n).Get(),tuple(sun.GetAttribute(n).GetTimeSamples())) for n in light_attrs}
 before=layer.ExportToString()
 try:
  # Begin with the present light; gently turn the sun and lower it over time.
  for t,dx,dy in ((0,0,0),(310,-2,8),(620,-6,17),(930,-10,26),(1240,-13,35)):
   if not rot.Set(Gf.Vec3d(base[0]+dx,base[1]+dy,base[2]),Usd.TimeCode(t)):raise RuntimeError('Unable to animate the sun.')
  directions=[]
  for t in range(0,1241,5):
   matrix=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(sun)
   d=matrix.TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized()
   if not all(math.isfinite(v) for v in d) or d[1]>=-.45:raise RuntimeError('The sun would fall too close to or below the horizon.')
   directions.append(d)
  if (directions[0]-directions[-1]).GetLength()<.30:raise RuntimeError('The sun direction did not change enough.')
  if rot.Get(Usd.TimeCode(0))!=base:raise RuntimeError('The opening sunlight changed unexpectedly.')
  if {n:(sun.GetAttribute(n).Get(),tuple(sun.GetAttribute(n).GetTimeSamples())) for n in light_attrs}!=old_lighting:raise RuntimeError('The light intensity or colour changed unexpectedly.')
  if not sun.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not record the sunlight update.')
 except Exception as exc:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the stage; do not save it.') from exc
  raise RuntimeError('The sunlight update was not applied; the original stage was restored: '+str(exc)) from exc
 print('Sunlight direction animated across the timeline; the scene has not been saved.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
 apply(omni.usd.get_context().get_stage())
