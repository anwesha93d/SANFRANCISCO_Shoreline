"""Apply the verified *partial* waterfront changes to the open Composer stage.

The fixed bridge, raised display, and combined rise indicators are included.
Fog replacement and character animation are NOT implemented or verified.
This script never saves or creates a USD copy. Pause the timeline before use.
"""
from pathlib import Path
import importlib.util
from pxr import Usd,UsdGeom

FOLDER=Path(__file__).resolve().parent

def _module(name):
 path=FOLDER/(name+'.py')
 if not path.is_file():raise RuntimeError('Missing required companion script: '+str(path))
 spec=importlib.util.spec_from_file_location(name,str(path))
 if not spec or not spec.loader:raise RuntimeError('Cannot load '+str(path))
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def apply_to_stage(stage):
 if not stage:raise RuntimeError('Open the waterfront stage before running this script.')
 root=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Choose the editable root layer before running.')
 if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('This is not the expected waterfront timeline; no changes made.')
 bridge=_module('waterfront_bridge_screen_partial_20261126')
 gauges=_module('combined_water_gauges_working_20261126')
 before=root.ExportToString()
 try:
  bridge.apply(stage)
  gauges.apply(stage)
  water=stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');w0=water.Get(0)[1]
  b=stage.GetPrimAtPath(bridge.BRIDGE).GetAttribute('xformOp:translate');b0=b.Get(0)
  marker=stage.GetPrimAtPath(gauges.GUIDE.AppendChild('WaterRiseIndicator_20261126')).GetAttribute('xformOp:translate')
  fill=stage.GetPrimAtPath(gauges.METER.AppendChild('RiseFill')).GetAttribute('xformOp:scale')
  for t in (0,160,320,480,640,800,960,1120,1240):
   rise=water.Get(t)[1]-w0
   if (b.Get(t)-b0).GetLength()>.001 or abs(marker.Get(t)[1]-rise)>.001 or abs(fill.Get(t)[1]-max(.1,1.5*rise))>.02:raise RuntimeError('Timeline verification failed at frame '+str(t))
 except Exception:
  if not root.ImportFromString(before) or root.ExportToString()!=before:raise RuntimeError('Rollback failed. Do not save; reopen the scene.')
  raise
 print('Partial changes applied without saving: fixed bridge, raised screen, synchronized thermometer and rise indicator.')
 print('NOT included: fog replacement, researcher and audience animation, final visual validation.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply_to_stage(omni.usd.get_context().get_stage())
