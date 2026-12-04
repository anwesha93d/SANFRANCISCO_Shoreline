"""Apply the two research-robot updates to the currently open future stage.

Use once with playback paused. The USD scene is not saved automatically.
If either update fails, the current root-layer edits are restored.
"""
import runpy
from pathlib import Path
import omni.usd,omni.timeline

folder=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts')
stage=omni.usd.get_context().get_stage()
if not stage:raise RuntimeError('Open the future waterfront scene first.')
if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the preview.')
layer=stage.GetRootLayer()
if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
markers=('/Future_Humanoid_Research_Station_20261128','/Future_Visible_Manta_Research_Robot_20261128')
if any(stage.GetPrimAtPath(p) for p in markers):raise RuntimeError('A robot update is already present; do not run the combined preview again.')
before=layer.ExportToString()
try:
 runpy.run_path(str(folder/'future_humanoid_research_platform.py'),run_name='__main__')
 runpy.run_path(str(folder/'future_humanoid_console_visibility.py'),run_name='__main__')
 runpy.run_path(str(folder/'future_humanoid_lab_telemetry.py'),run_name='__main__')
 runpy.run_path(str(folder/'future_manta_visibility_upgrade.py'),run_name='__main__')
 print('Both robot updates applied. The scene has not been saved.')
except Exception:
 if not layer.ImportFromString(before):raise RuntimeError('Could not restore the original root layer; do not save.')
 raise
