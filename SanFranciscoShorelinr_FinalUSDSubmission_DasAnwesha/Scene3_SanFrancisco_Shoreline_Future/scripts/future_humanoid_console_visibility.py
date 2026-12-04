"""Open the research console base so the humanoid remains visible.

Uses four narrow supports instead of the existing solid base. The stage is not
saved and robot movement, console top, and projection data are unchanged.
"""
from pxr import Gf,UsdGeom,UsdShade
ROOT='/Future_Humanoid_Research_Station_20261128'
MARK=ROOT+'/OpenConsoleSupports_20261128'
def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The open console supports already exist.')
 base=stage.GetPrimAtPath(ROOT+'/ConsoleBase');dark=UsdShade.Material(stage.GetPrimAtPath(ROOT+'/Looks/DarkMetal'))
 if not base or not dark:raise RuntimeError('The research station console is missing.')
 vis=UsdGeom.Imageable(base).GetVisibilityAttr()
 if vis.GetTimeSamples():raise RuntimeError('The console visibility is animated; inspect it first.')
 before=layer.ExportToString()
 try:
  vis.Set('invisible');UsdGeom.Xform.Define(stage,MARK)
  for i,(x,z) in enumerate(((12,-38),(12,38),(52,-38),(52,38))):
   c=UsdGeom.Cube.Define(stage,MARK+'/Support_%02d'%i);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(x,95,z));c.AddScaleOp().Set(Gf.Vec3f(5,104,5));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(dark)
  print('Research console opened for a clearer view of the robot. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save.')
  raise
if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
 apply(omni.usd.get_context().get_stage())
