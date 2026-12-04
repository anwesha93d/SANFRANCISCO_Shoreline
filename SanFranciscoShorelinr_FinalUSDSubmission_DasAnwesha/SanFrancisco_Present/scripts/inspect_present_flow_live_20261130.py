"""Read-only audit of visible fog in the open Present scene."""
from pathlib import Path
from pxr import Usd,UsdGeom
import omni.usd
stage=omni.usd.get_context().get_stage()
if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_present.usd':
    raise RuntimeError('Open the Present scene first.')
lines=[]
for prim in stage.Traverse():
    typ=prim.GetTypeName();name=str(prim.GetPath())
    if not (typ.startswith('Flow') or 'fog' in name.lower() or 'mist' in name.lower()):continue
    vis=UsdGeom.Imageable(prim).ComputeVisibility() if prim.IsA(UsdGeom.Imageable) else 'n/a'
    lines.append('PRIM '+name+' type='+typ+' visible='+str(vis))
    for a in prim.GetAttributes():
        key=a.GetName().lower()
        if any(q in key for q in ('velocity','time','speed','turbulence','vorticity','buoyancy','gravity','damping','position','density','smoke','fade','enable','couplerate')) and (a.HasAuthoredValueOpinion() or a.Get() is not None):
            lines.append('  '+a.GetName()+' = '+str(a.Get())+' samples='+str(a.GetTimeSamples())+' connections='+str(a.GetConnections()))
out=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\present_flow_live_audit_20261130.txt')
out.write_text('\n'.join(lines),encoding='utf-8')
print('Present fog read-only audit complete:',len(lines),'entries; no scene edits.')
