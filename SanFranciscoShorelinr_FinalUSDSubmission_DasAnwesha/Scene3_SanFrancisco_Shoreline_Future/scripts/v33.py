"""Swap the initial soft-water preview for a lighter reflective sheen."""
from pathlib import Path
from pxr import Sdf,Usd,UsdGeom,UsdShade
import omni.usd,omni.timeline,omni.mdl.neuraylib

target=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts\Water_Balanced_Sheen_20261126.mdl')
if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before adjusting the water.')
if not target.is_file() or 'roughness_u: 0.025f, roughness_v: 0.025f' not in target.read_text(encoding='utf8'):raise RuntimeError('The balanced water material is missing or unexpected.')
loader=omni.mdl.neuraylib.get_neuraylib();module=loader.createMdlModule(target.resolve().as_uri()) if loader else None
try:
 if not module or not module.valid():raise RuntimeError('Balanced water material could not compile.')
finally:
 if module:loader.destroyMdlModule(module)
s=omni.usd.get_context().get_stage();layer=s.GetRootLayer();shader=s.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader');source=shader.GetAttribute('info:mdl:sourceAsset') if shader else None
if s.GetEditTarget().GetLayer()!=layer or not source or Path(source.Get().path).name!='Water_Subtle_Reflection_20261126.mdl':raise RuntimeError('The initial water preview is not present; no changes made.')
water=s.GetPrimAtPath('/World/Water');rise=water.GetAttribute('xformOp:translate');wave=shader.GetAttribute('inputs:level_progressive_v_motion')
def snap(a):return a.Get(),tuple((t,a.Get(Usd.TimeCode(t))) for t in a.GetTimeSamples())
before=(snap(rise),snap(wave));original=layer.ExportToString()
try:
 if not source.Set(Sdf.AssetPath(target.resolve().as_posix())) or not source.Get().resolvedPath:raise RuntimeError('Could not assign balanced water material.')
 if before!=(snap(rise),snap(wave)):raise RuntimeError('Water animation changed unexpectedly.')
except Exception:
 if not layer.ImportFromString(original):raise RuntimeError('Could not restore scene; do not save.')
 raise
print('Balanced water sheen applied; waves, water rise and sunlight animation are unchanged. Scene not saved.')
