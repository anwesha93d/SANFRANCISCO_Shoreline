"""Read-only inspection of the live Present sailboat and water."""
from pathlib import Path
from pxr import Usd,UsdGeom
import omni.usd
stage=omni.usd.get_context().get_stage()
if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open the Present scene first.')
paths=('/World/Present_Shore_Life_2026/Sailboat','/World/Present_Water/Water_Surface','/World/Present_Water','/World/Present_Shore_Life_2026')
lines=['timeline %s %s fps %s'%(stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())]
for path in paths:
    p=stage.GetPrimAtPath(path);lines.append('PRIM '+path+' '+str(bool(p)))
    if not p:continue
    for a in p.GetAttributes():
        if a.GetName().startswith('xformOp:') or a.GetName()=='xformOpOrder':
            times=a.GetTimeSamples(); lines.append('%s default=%s keys=%s'%(a.GetName(),a.Get(),times))
            for t in (0,120,330,660,990,1320):lines.append(' t%s=%s'%(t,a.Get(Usd.TimeCode(t))))
    for t in (0,330,660,990,1320):
        try:
            b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
            lines.append(' bbox t%s %s %s'%(t,b.GetMin(),b.GetMax()))
        except Exception as e:lines.append(' bbox failed '+str(e))
    if path.endswith('Sailboat'):
        for child in p.GetChildren():lines.append(' child %s %s'%(child.GetPath(),child.GetTypeName()))
out=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\present_boat_live_audit_20261130.txt')
out.write_text('\n'.join(lines),encoding='utf-8')
print('Inspected Present boat and water; no changes made.')
