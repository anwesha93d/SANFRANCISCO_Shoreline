"""Illustrative month-by-month sun cycle for the open waterfront scene.

One year of changing sunlight is compressed into the existing visual timeline.
It is an artistic seasonal cycle, not historical or projected solar data.
Run in Composer with playback paused. The script does not save the stage.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdLux

SUN=Sdf.Path('/Environment/DistantLight');SKY=Sdf.Path('/Environment/Sky')
WATER=Sdf.Path('/World/Water');SHADER=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MARK='userProperties:seasonalSunCycle20261126'
KEYS=[round(i*1240/12) for i in range(13)]

def req(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene element: '+str(path))
 return p

def snapshot(stage):
 result=[]
 for path,name in ((WATER,'xformOp:translate'),(SHADER,'info:mdl:sourceAsset'),(SHADER,'inputs:level_progressive_v_motion'),(Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck'),'xformOp:translate')):
  a=req(stage,path).GetAttribute(name)
  if not a:raise RuntimeError('Scene property is unavailable: '+str(path)+' '+name)
  times=a.GetTimeSamples();result.append((a.Get(),tuple(times),tuple(a.Get(Usd.TimeCode(t)) for t in times),tuple(a.GetConnections())))
 return tuple(result)

def apply(stage):
 if not stage:raise RuntimeError('Open the waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable scene root layer.')
 if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('Expected the existing waterfront timeline.')
 sun=req(stage,SUN);sky=req(stage,SKY);shader=req(stage,SHADER)
 if not sun.IsA(UsdLux.DistantLight) or not sky.IsA(UsdLux.DomeLight):raise RuntimeError('The daylight setup differs from the expected scene.')
 if sun.GetAttribute(MARK):raise RuntimeError('The seasonal sun cycle is already present.')
 if not shader.GetAttribute('userProperties:clearSunSubtleWater20261126'):raise RuntimeError('The current daylight and water preview was not found.')
 attrs=(sun.GetAttribute('xformOp:rotateXYZ'),sun.GetAttribute('inputs:colorTemperature'),sun.GetAttribute('inputs:exposure'),sky.GetAttribute('inputs:exposure'),sky.GetAttribute('inputs:colorTemperature'))
 if not all(attrs):raise RuntimeError('A daylight control is missing.')
 if not all(a.GetTimeSamples()==[0.,310.,620.,930.,1240.] for a in attrs):raise RuntimeError('The existing daylight animation differs from the expected preview.')
 if not sun.GetAttribute('inputs:enableColorTemperature').Get() or not sky.GetAttribute('inputs:enableColorTemperature').Get():raise RuntimeError('Light color temperature is disabled.')
 for a in attrs:
  if a.GetConnections() or any(spec.layer==stage.GetSessionLayer() for spec in a.GetPropertyStack()):raise RuntimeError('A stronger layer or connection controls '+str(a.GetPath()))
 if (attrs[0].Get(Usd.TimeCode(0))-Gf.Vec3d(-105,0,0)).GetLength()>.01:raise RuntimeError('The opening sun angle differs from the expected scene.')
 base=snapshot(stage);before=layer.ExportToString()
 try:
  for a in attrs:
   for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
  for i,t in enumerate(KEYS):
   phase=0. if i==12 else 2*math.pi*i/12.;season=(1.-math.cos(phase))/2.
   # Start in summer; lower sun and less ambient light toward winter.
   values=(Gf.Vec3d(-130.+25.*math.cos(phase),50.*math.sin(phase),0.),7250.-3050.*season,9.25+.30*season,9.30-.45*season,6250.-1250.*season)
   for attr,val in zip(attrs,values):
    if not attr.Set(val,Usd.TimeCode(t)):raise RuntimeError('Could not animate '+str(attr.GetPath()))
  dirs=[]
  for t in range(1241):
   d=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(sun).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized()
   if not all(math.isfinite(v) for v in d) or d[1]>=-.40:raise RuntimeError('Sun would pass below the intended daylight range.')
   dirs.append(d)
  if (dirs[0]-dirs[620]).GetLength()<.75:raise RuntimeError('The seasonal sunlight change is too small.')
  if (dirs[0]-dirs[-1]).GetLength()>1.e-5:raise RuntimeError('Seasonal sunlight does not loop smoothly.')
  if snapshot(stage)!=base:raise RuntimeError('Water or deck animation changed unexpectedly.')
  if not sun.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not record the seasonal update.')
  sun.SetCustomDataByKey('seasonalSunNote','Illustrative 12-month lighting cycle compressed into the timeline; not solar data.')
 except Exception as exc:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the original scene; do not save.') from exc
  raise RuntimeError('Seasonal sunlight was not applied; previous edits were restored: '+str(exc)) from exc
 print('Seasonal sunlight cycle applied across 12 months; water finish and animation are unchanged. Scene not saved.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
 apply(omni.usd.get_context().get_stage())
