"""Raise the existing waterfront surveillance patrol by 1 metre.

Run once in the open Future scene, with playback paused. Does not save.
"""
from pxr import Gf,Usd,UsdGeom

MARK='/Future_Raise_Surveillance_Drone_20261129'
PATROL='/Future_Lab_Robot_And_Aerial_Patrol_20261129'
CRAFT='/Future_Visible_Manta_Research_Robot_20261128/Craft'
WATER='/World/Water'
RAISE_CM=100.0

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The surveillance drone has already been raised.')
 if not stage.GetPrimAtPath(PATROL):raise RuntimeError('Apply the lab robot and aerial patrol update first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 craft=stage.GetPrimAtPath(CRAFT);water=stage.GetPrimAtPath(WATER)
 if not craft or not water:raise RuntimeError('The surveillance drone or water is missing.')
 move=craft.GetAttribute('xformOp:translate');wa=water.GetAttribute('xformOp:translate')
 keys=move.GetTimeSamples() if move else [];wk=wa.GetTimeSamples() if wa else []
 if len(keys)<10 or len(wk)<2:raise RuntimeError('The expected patrol or water animation is missing.')
 matrix=UsdGeom.XformCache(Usd.TimeCode(keys[0])).GetLocalToWorldTransform(craft.GetParent())
 if (matrix.TransformDir(Gf.Vec3d(0,1,0))-Gf.Vec3d(0,1,0)).GetLength()>1e-5:raise RuntimeError('The drone parent orientation has changed.')
 values=[move.Get(t) for t in keys];water_values=[wa.Get(t) for t in wk];before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  for t,v in zip(keys,values):move.Set(type(v)(v[0],v[1]+RAISE_CM,v[2]),Usd.TimeCode(t))
  if move.GetTimeSamples()!=keys or wa.GetTimeSamples()!=wk or [wa.Get(t) for t in wk]!=water_values:raise RuntimeError('The patrol timing or water animation changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Raises the existing surveillance patrol by 100 cm while preserving its route and timing.')
  print('Surveillance drone raised by 1 metre. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
