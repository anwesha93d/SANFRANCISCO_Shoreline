"""Extend the existing distant Flow fog sideways without moving it forward.

Run on the open past stage. Two previously disabled emitters extend the bank
at the same depth, height, density, size and velocity. USD is not saved.
"""
from pathlib import Path
from pxr import Gf

ROOT='/Past_White_Flow_Fog_20261129'
MARK='pastFogWider20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer first.')
    root=stage.GetPrimAtPath(ROOT)
    if not root: raise RuntimeError('The distant fog bank was not found.')
    if root.GetCustomDataByKey(MARK):
        print('The fog bank is already wider; no repeated adjustment made.')
        return
    banks=[stage.GetPrimAtPath(ROOT+'/Bank_%02d'%i) for i in range(7)]
    if any(not p or p.GetTypeName()!='FlowEmitterSphere' for p in banks):
        raise RuntimeError('The expected Flow fog emitters are unavailable.')
    def attr(p,n):
        a=p.GetAttribute(n)
        if not a or a.GetTimeSamples() or a.GetConnections() or a.Get() is None:
            raise RuntimeError('Fog control differs from expected: '+str(p.GetPath())+'.'+n)
        return a
    pos=[attr(p,'position').Get() for p in banks[:5]]
    if not all(attr(p,'enabled').Get() for p in banks[:5]):
        raise RuntimeError('The five original fog emitters are not active.')
    if any(attr(p,'enabled').Get() for p in banks[5:]):
        raise RuntimeError('The extra emitters are already in use; no changes made.')
    spacing=float(pos[1][0]-pos[0][0])
    if spacing<=0 or any(abs((pos[i][0]-pos[i-1][0])-spacing)>1 for i in range(1,5)):
        raise RuntimeError('Fog bank spacing differs from expected; no changes made.')
    if any(abs(v[1]-pos[2][1])>.1 or abs(v[2]-pos[2][2])>.1 for v in pos):
        raise RuntimeError('The existing fog bank is not aligned; no changes made.')
    center=banks[2]
    names=('radius','radiusIsWorldSpace','smoke','coupleRateSmoke','velocity','coupleRateVelocity','layer')
    reference={n:attr(center,n).Get() for n in names}
    edits=[]
    for p,x in zip(banks[5:],(pos[0][0]-spacing,pos[4][0]+spacing)):
        values=dict(reference)
        values.update(position=Gf.Vec3f(x,pos[2][1],pos[2][2]),enabled=True)
        for n,v in values.items():
            a=attr(p,n);edits.append((a,a.Get(),v))
    try:
        for a,old,v in edits:
            if not a.Set(v): raise RuntimeError('Could not update fog: '+a.GetName())
        root.SetCustomDataByKey(MARK,True)
        print('Distant Flow fog widened from 5 emitters to 7, at the same depth and density. Scene not saved.')
        print('The added fog fills gradually as Flow simulates; allow it to warm before recording.')
    except Exception:
        for a,old,v in reversed(edits): a.Set(old)
        root.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before widening the fog.')
    apply(omni.usd.get_context().get_stage())
