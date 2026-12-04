"""More visible sunlight movement and gently softened ocean reflections.

Run on the open waterfront stage while paused. The existing animated waves,
sea-level rise, people, fog and camera stay intact. The scene is not saved.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdLux,UsdShade

ROOT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts')
MDL=ROOT/'Water_Subtle_Reflection_20261126.mdl'
SUN=Sdf.Path('/Environment/DistantLight');SKY=Sdf.Path('/Environment/Sky')
WATER=Sdf.Path('/World/Water');MAT=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves');SHADER=MAT.AppendChild('Shader')
MARK='userProperties:clearSunSubtleWater20261126'

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element missing: '+str(path))
 return p

def validate_material(path=MDL):
 if not path.is_file():raise RuntimeError('The softened water material is missing: '+str(path))
 text=path.read_text(encoding='utf8')
 if 'roughness_u: 0.10f, roughness_v: 0.10f' not in text or 'Copyright 2024 NVIDIA Corporation' not in text or 'export material Water_Blue_Ocean_Perlinwaves(' not in text:raise RuntimeError('The water material does not match the checked version.')
 try:
  import omni.mdl.neuraylib
  loader=omni.mdl.neuraylib.get_neuraylib()
  if not loader:raise RuntimeError('The Composer material compiler is unavailable.')
  module=loader.createMdlModule(path.resolve().as_uri())
  try:
   if not module or not module.valid():raise RuntimeError('The water material could not compile.')
  finally:
   if module:loader.destroyMdlModule(module)
 except ImportError as exc:raise RuntimeError('The Composer material compiler is unavailable.') from exc

def snapshot_animation(s):
 result=[]
 for path,name in ((WATER,'xformOp:translate'),(SHADER,'inputs:level_progressive_v_motion'),(Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck'),'xformOp:translate')):
  p=req(s,path);a=p.GetAttribute(name)
  if not a:raise RuntimeError('Existing animation missing: '+str(path))
  times=a.GetTimeSamples();result.append((a.Get(),tuple(times),tuple(a.Get(Usd.TimeCode(t)) for t in times)))
 return result

def apply(s,material_path=MDL):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if (s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y:raise RuntimeError('Expected the waterfront timeline and Y-up scene.')
 sun=req(s,SUN);sky=req(s,SKY);shader=req(s,SHADER);water=req(s,WATER)
 if not sun.IsA(UsdLux.DistantLight) or not sky.IsA(UsdLux.DomeLight) or not shader.IsA(UsdShade.Shader):raise RuntimeError('Unexpected light or water shader type.')
 if shader.GetAttribute(MARK):raise RuntimeError('This sunlight and water update is already present.')
 bound=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0]
 if not bound or bound.GetPath()!=MAT:raise RuntimeError('The water uses a different material.')
 source=shader.GetAttribute('info:mdl:sourceAsset');sub=shader.GetAttribute('info:mdl:sourceAsset:subIdentifier');asset=source.Get() if source else None
 if not asset or Path(asset.path).name.lower() not in ('water_ocean_material_reference.mdl','water_gentle_reflection_20261124.mdl','water_soft_reflection.mdl') or not sub or sub.Get()!='Water_Blue_Ocean_Perlinwaves':raise RuntimeError('The existing ocean material differs from the expected version.')
 if not material_path.is_file():raise RuntimeError('The softened ocean material is missing.')
 rot=sun.GetAttribute('xformOp:rotateXYZ');temp=sun.GetAttribute('inputs:colorTemperature');sunexp=sun.GetAttribute('inputs:exposure');skyexp=sky.GetAttribute('inputs:exposure')
 if not all((rot,temp,sunexp,skyexp)):raise RuntimeError('Sun or sky controls are missing.')
 if (rot.Get()-Gf.Vec3d(-105,0,0)).GetLength()>.01:raise RuntimeError('The base sun orientation differs from the expected scene.')
 previous=rot.GetTimeSamples()
 if previous and previous!=[0.,310.,620.,930.,1240.]:raise RuntimeError('The existing sunlight movement differs from the previous preview.')
 if previous and not sun.GetAttribute('userProperties:waterfrontSunMotion20261126'):raise RuntimeError('The existing sun animation was not made by the previous preview.')
 if any(a.GetTimeSamples() or a.GetConnections() for a in (temp,sunexp,skyexp,source)):raise RuntimeError('An existing light or material control is animated or connected.')
 for a in (rot,temp,sunexp,skyexp,source):
  if any(spec.layer==s.GetSessionLayer() for spec in a.GetPropertyStack()):raise RuntimeError('A stronger session layer controls '+str(a.GetPath()))
 if not sun.GetAttribute('inputs:enableColorTemperature').Get():raise RuntimeError('The sun color temperature is disabled.')
 if not (abs(temp.Get()-7250.)<1 and abs(sunexp.Get()-9.25)<.01 and abs(skyexp.Get()-9.3)<.01):raise RuntimeError('The existing daylight differs from the previous preview.')
 anim=snapshot_animation(s);before=layer.ExportToString()
 try:
  # A visible daylight arc: high midday to a lower, warmer afternoon sun.
  for t,x,y,k,se,ae in ((0,-105,0,7250,9.25,9.30),(310,-115,13,6950,9.30,9.26),(620,-126,28,6500,9.35,9.21),(930,-136,44,6100,9.40,9.16),(1240,-145,60,5750,9.43,9.12)):
   tc=Usd.TimeCode(t)
   for attr,value in ((rot,Gf.Vec3d(x,y,0)),(temp,float(k)),(sunexp,float(se)),(skyexp,float(ae))):
    if not attr.Set(value,tc):raise RuntimeError('Could not update '+str(attr.GetPath()))
  if not source.Set(Sdf.AssetPath(material_path.resolve().as_posix())) or not source.Get().resolvedPath:raise RuntimeError('Could not assign the softened ocean material.')
  directions=[]
  for t in range(0,1241,5):
   d=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(sun).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized()
   if not all(math.isfinite(v) for v in d) or d[1]>=-.50:raise RuntimeError('The sun moves below the intended daylight arc.')
   directions.append(d)
  if (directions[-1]-directions[0]).GetLength()<.70:raise RuntimeError('Sunlight movement is too small.')
  if snapshot_animation(s)!=anim:raise RuntimeError('The water or deck animation changed unexpectedly.')
  if not shader.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not mark the update.')
 except Exception as exc:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the prior scene; do not save it.') from exc
  raise RuntimeError('The update was rolled back: '+str(exc)) from exc
 print('Updated the sunlight arc and softened the ocean reflections. Scene not saved.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
 validate_material();apply(omni.usd.get_context().get_stage())
