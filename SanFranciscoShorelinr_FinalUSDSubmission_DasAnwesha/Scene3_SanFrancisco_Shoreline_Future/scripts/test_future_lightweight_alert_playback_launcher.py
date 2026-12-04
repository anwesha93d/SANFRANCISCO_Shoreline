import runpy,sys,types
from pxr import Usd
import future_stable_alert_drone_lights_scientist_idle as previous
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone);s.Load('/Separate_Scientist_Podium_20261126')
if not s.GetPrimAtPath(previous.MARK):previous.apply(s)
rate=s.GetTimeCodesPerSecond();record={}
timeline=types.SimpleNamespace(is_playing=lambda:False,set_play_every_frame=lambda v:record.update(play_every_frame=v))
omni=types.ModuleType('omni');usd=types.ModuleType('omni.usd');tl=types.ModuleType('omni.timeline');usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:s);tl.get_timeline_interface=lambda:timeline;omni.usd=usd;omni.timeline=tl
sys.modules.update({'omni':omni,'omni.usd':usd,'omni.timeline':tl})
runpy.run_path('future_lightweight_alert_playback_idle_repair.py',run_name='__main__')
assert record=={'play_every_frame':False} and s.GetTimeCodesPerSecond()==rate
print('PASS one-run launcher requests real-time frame skipping without changing scene timecodes')
