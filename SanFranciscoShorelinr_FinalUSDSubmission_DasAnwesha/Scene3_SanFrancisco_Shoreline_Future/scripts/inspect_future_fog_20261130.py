"""Read the open Future stage fog configuration without modifying it."""
import omni.usd
from pxr import Usd, UsdGeom

stage=omni.usd.get_context().get_stage()
lines=['STAGE: '+stage.GetRootLayer().realPath]
for p in stage.Traverse():
    if ('fog' in p.GetName().lower() or 'mist' in p.GetName().lower() or p.GetTypeName().startswith('Flow')):
        lines.append('PRIM %s %s visible %s' % (p.GetPath(),p.GetTypeName(),UsdGeom.Imageable(p).ComputeVisibility()))
        if p.GetTypeName() in ('FlowEmitterSphere','FlowSimulate'):
            for n in ('timeScale','position','radius','velocity','smoke','enabled','layer','simulateWhenPaused'):
                a=p.GetAttribute(n)
                if a: lines.append('  %s %r samples %s' % (n,a.Get(),len(a.GetTimeSamples())))
with open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\future_fog_live_audit_20261130.txt','w',encoding='utf-8') as out:
    out.write('\n'.join(lines))
print('Future fog inspection complete:',len(lines),'lines.')
