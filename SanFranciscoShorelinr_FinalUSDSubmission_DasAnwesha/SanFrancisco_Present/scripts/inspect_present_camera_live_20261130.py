"""Compare the open camera's transforms with the last saved Present scene."""
from pathlib import Path
from pxr import Usd,Sdf
import omni.usd,omni.timeline
stage=omni.usd.get_context().get_stage()
path='/World/EstablishingShot'
layer=Sdf.Layer.OpenAsAnonymous(stage.GetRootLayer().realPath)
saved=Usd.Stage.Open(layer,load=Usd.Stage.LoadNone)
now=stage.GetPrimAtPath(path);old=saved.GetPrimAtPath(path)
lines=[]
for name in ('xformOp:translate','xformOp:rotateXYZ','xformOp:transform','xformOpOrder'):
    for label,prim in (('live',now),('saved',old)):
        attr=prim.GetAttribute(name)
        if not attr:continue
        times=attr.GetTimeSamples()
        vals=[(t,str(attr.Get(Usd.TimeCode(t)))) for t in times]
        lines.append('%s %s default=%s time280=%s samples=%s'%(label,name,attr.Get(),attr.Get(Usd.TimeCode(280)),vals))
Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\present_camera_live_audit_20261130.txt').write_text('\n'.join(lines),encoding='utf-8')
print('Saved and current camera transforms inspected; no camera edits.')
