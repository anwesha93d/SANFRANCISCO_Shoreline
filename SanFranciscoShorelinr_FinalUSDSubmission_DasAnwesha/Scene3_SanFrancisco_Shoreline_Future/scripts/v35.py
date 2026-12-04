"""Make the existing moving sunlight more legible as a daylight transition."""
from pxr import Sdf,Usd
import omni.usd,omni.timeline
if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
s=omni.usd.get_context().get_stage();layer=s.GetRootLayer();sun=s.GetPrimAtPath('/Environment/DistantLight');sky=s.GetPrimAtPath('/Environment/Sky');shader=s.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
if s.GetEditTarget().GetLayer()!=layer or not sun or not sky or not shader or not shader.GetAttribute('userProperties:clearSunSubtleWater20261126'):raise RuntimeError('Expected sunlight update is missing.')
st=sun.GetAttribute('inputs:colorTemperature');se=sun.GetAttribute('inputs:exposure');ae=sky.GetAttribute('inputs:exposure');sk=sky.GetAttribute('inputs:colorTemperature')
if not all((st,se,ae,sk)) or sk.GetTimeSamples():raise RuntimeError('The daylight controls differ from the expected preview.')
if abs(st.Get(Usd.TimeCode(1240))-5750)>1 or abs(sk.Get()-6250)>1:raise RuntimeError('Existing daylight differs from the previous preview.')
original=layer.ExportToString()
try:
 for t,k,sx,ax,kt in ((0,7250,9.25,9.30,6250),(310,6800,9.32,9.23,6080),(620,6200,9.40,9.15,5850),(930,5500,9.50,9.07,5600),(1240,4800,9.58,9.00,5350)):
  for attr,val in ((st,k),(se,sx),(ae,ax),(sk,kt)):
   if not attr.Set(float(val),Usd.TimeCode(t)):raise RuntimeError('Could not animate daylight colour.')
except Exception:
 if not layer.ImportFromString(original):raise RuntimeError('Could not restore scene; do not save.')
 raise
print('A warmer, more visible daylight transition is now applied. Scene not saved.')
