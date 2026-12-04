"""Coordinate a robot status light with a pulse at the scientists' lab.

Illustrative timeline animation; not live sensor data. Does not save or change
the existing water or lighting. Run on the open scene with playback paused.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade
ROOT='/Future_Humanoid_Research_Station_20261128'
MARK=ROOT+'/RobotTelemetry_20261128'
BODY=ROOT+'/Robot/Asset/Waterfront_Research_Robot_V2'
LAB='/Separate_Scientist_Podium_20261126/Future_Research_Lab_20261126'
def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('Humanoid telemetry is already present.')
 if not stage.GetPrimAtPath(BODY) or not stage.GetPrimAtPath(LAB+'/SideConsoleDisplay'):raise RuntimeError('The humanoid or research lab console is missing.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start:raise RuntimeError('The stage timeline is empty.')
 old=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  material=UsdShade.Material.Define(stage,MARK+'/Pulse_Material');shader=UsdShade.Shader.Define(stage,MARK+'/Pulse_Material/Surface');shader.CreateIdAttr('UsdPreviewSurface')
  shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.03,.34,.40));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35)
  light=shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f);material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
  strip=UsdGeom.Cube.Define(stage,BODY+'/Research_Status_Signal');strip.CreateSizeAttr(1);strip.AddTranslateOp().Set(Gf.Vec3d(0,-.106,1.39));strip.AddScaleOp().Set(Gf.Vec3f(.065,.007,.016));UsdShade.MaterialBindingAPI.Apply(strip.GetPrim()).Bind(material)
  beacon=UsdGeom.Sphere.Define(stage,LAB+'/Humanoid_Received_Signal_20261128');beacon.CreateRadiusAttr(1);beacon.AddTranslateOp().Set(Gf.Vec3d(92,109,-112));beacon.AddScaleOp().Set(Gf.Vec3f(3,5,5));UsdShade.MaterialBindingAPI.Apply(beacon.GetPrim()).Bind(material)
  frames=sorted(set([start,end]+[start+i*10 for i in range(int((end-start)//10)+1)]))
  for t in frames:
   p=(t-start)/(end-start);pulse=(.5+.5*math.sin((p-.33)*math.pi*16)) if .33<=p<=.67 else 0
   light.Set(Gf.Vec3f(.01+.03*pulse,.05+.65*pulse,.06+.75*pulse),Usd.TimeCode(t))
  print('Robot and lab telemetry pulses added. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(old):raise RuntimeError('Rollback failed; do not save.')
  raise
if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
 apply(omni.usd.get_context().get_stage())
