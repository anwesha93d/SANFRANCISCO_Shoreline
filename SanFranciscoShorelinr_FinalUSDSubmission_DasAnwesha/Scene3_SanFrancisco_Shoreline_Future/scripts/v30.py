"""Read the active stage lighting without changing the scene."""
import json
import omni.usd,omni.timeline
from pxr import Usd,UsdGeom,UsdLux
s=omni.usd.get_context().get_stage()
report={'timeline':[s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond()],'up':str(UsdGeom.GetStageUpAxis(s)),'currentSeconds':omni.timeline.get_timeline_interface().get_current_time(),'editLayer':s.GetEditTarget().GetLayer().identifier,'rootLayer':s.GetRootLayer().identifier,'lights':[]}
for p in s.Traverse():
 if not (p.IsA(UsdLux.DistantLight) or p.IsA(UsdLux.DomeLight)):continue
 entry={'path':str(p.GetPath()),'type':p.GetTypeName(),'visibility':str(UsdGeom.Imageable(p).ComputeVisibility()),'properties':{}}
 for a in p.GetAttributes():
  if a.GetName().startswith(('xformOp','inputs:')):
   entry['properties'][a.GetName()]={'default':str(a.Get()),'samples':a.GetTimeSamples()}
 if UsdGeom.Xformable(p):
  entry['matrices']=[str(UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(p)) for t in [s.GetStartTimeCode(),(s.GetStartTimeCode()+s.GetEndTimeCode())/2,s.GetEndTimeCode()]]
 report['lights'].append(entry)
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\live_sunlight_report_20261126.json'
with open(path,'w',encoding='utf8') as f:json.dump(report,f,indent=2)
print('Sunlight inspection complete:',path)
