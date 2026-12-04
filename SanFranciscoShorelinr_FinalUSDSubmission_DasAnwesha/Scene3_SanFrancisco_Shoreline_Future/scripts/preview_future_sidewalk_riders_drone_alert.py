"""Add the broad-sidewalk riders and the drone alert to the open scene."""
import runpy
from pathlib import Path
import omni.usd,omni.timeline

folder=Path(__file__).resolve().parent
stage=omni.usd.get_context().get_stage()
if not stage:raise RuntimeError('Open the future waterfront scene first.')
if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the preview.')
layer=stage.GetRootLayer()
if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
steps=(('/Future_Broad_Sidewalk_Riders_20261129','future_sidewalk_cyclist_and_skater.py'),('/Future_Drone_Water_Level_Alert_20261129','future_drone_water_level_alert.py'))
pending=[filename for marker,filename in steps if not stage.GetPrimAtPath(marker)]
if not pending:raise RuntimeError('The sidewalk riders and drone alert are already present.')
before=layer.ExportToString()
try:
 for name in pending:runpy.run_path(str(folder/name),run_name='__main__')
 print('Sidewalk riders and drone alert are ready. The scene has not been saved.')
except Exception:
 if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
 raise
