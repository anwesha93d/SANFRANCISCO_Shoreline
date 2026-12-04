import runpy,sys,types
from pxr import Usd
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone);s.Load('/World/Waterfront_Reference_Models')
omni=types.ModuleType('omni');usd=types.ModuleType('omni.usd');timeline=types.ModuleType('omni.timeline')
usd.get_context=lambda:types.SimpleNamespace(get_stage=lambda:s)
timeline.get_timeline_interface=lambda:types.SimpleNamespace(is_playing=lambda:False)
omni.usd=usd;omni.timeline=timeline;sys.modules.update({'omni':omni,'omni.usd':usd,'omni.timeline':timeline})
runpy.run_path('preview_future_sidewalk_riders_drone_alert.py',run_name='__main__')
assert s.GetPrimAtPath('/Future_Broad_Sidewalk_Riders_20261129') and s.GetPrimAtPath('/Future_Drone_Water_Level_Alert_20261129')
print('PASS one-run launcher on open stage')
