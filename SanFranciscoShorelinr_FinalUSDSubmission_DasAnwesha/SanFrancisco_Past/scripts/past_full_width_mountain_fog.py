"""Extend the existing distant Flow fog across the mountain-front camera.

Runs in the open past scene. Keeps the original fog height, depth, density,
radius and drift; extends the row with four matching emitters. Does not save.
"""
from pathlib import Path
from pxr import Gf,Sdf

ROOT='/Past_White_Flow_Fog_20261129'
MARK='pastFullWidthMountainFog20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    root=stage.GetPrimAtPath(ROOT)
    if not root:raise RuntimeError('The distant Flow fog was not found.')
    if root.GetCustomDataByKey(MARK):
        print('Full-width mountain fog is already configured.');return
    banks=[stage.GetPrimAtPath(ROOT+'/Bank_%02d'%i) for i in range(9)]
    if any(not p or p.GetTypeName()!='FlowEmitterSphere' for p in banks):
        raise RuntimeError('The expected Flow emitters are unavailable.')
    if any(stage.GetPrimAtPath(ROOT+'/Bank_%02d'%i) for i in (9,10)):
        raise RuntimeError('Additional fog emitter names are already in use; no changes made.')
    def attr(p,n):
        a=p.GetAttribute(n)
        if not a or a.GetTimeSamples() or a.GetConnections() or a.Get() is None:
            raise RuntimeError('Fog property is not static: '+str(p.GetPath())+'.'+n)
        return a
    positions=[attr(p,'position').Get() for p in banks[:7]]
    enabled=[bool(attr(p,'enabled').Get()) for p in banks]
    if enabled != [True]*7+[False]*2:
        raise RuntimeError('The existing fog bank differs from the expected seven emitters.')
    xs=sorted(float(p[0]) for p in positions)
    steps=[xs[i+1]-xs[i] for i in range(6)]
    spacing=sum(steps)/len(steps)
    if spacing<=0 or any(abs(step-spacing)>1 for step in steps):
        raise RuntimeError('The existing fog row has irregular spacing.')
    if any(abs(v[1]-positions[2][1])>.1 or abs(v[2]-positions[2][2])>.1 for v in positions):
        raise RuntimeError('The fog row is not aligned; no changes made.')
    source=banks[2];src_path=source.GetPath()
    if not layer.GetPrimAtPath(src_path):raise RuntimeError('The reference fog emitter is not authored on the root layer.')
    names=('radius','radiusIsWorldSpace','smoke','coupleRateSmoke','velocity','coupleRateVelocity','layer')
    ref={name:attr(source,name).Get() for name in names}
    edits=[];created=[]
    for p,x in zip(banks[7:],(xs[0]-spacing,xs[-1]+spacing)):
        values=dict(ref);values.update(position=Gf.Vec3f(x,positions[2][1],positions[2][2]),enabled=True)
        for name,value in values.items():
            a=attr(p,name);edits.append((a,a.Get(),value))
    try:
        for a,old,value in edits:
            if not a.Set(value):raise RuntimeError('Could not extend fog emitter.')
        for index,x in ((9,xs[0]-2*spacing),(10,xs[-1]+2*spacing)):
            dest=Sdf.Path(ROOT+'/Bank_%02d'%index)
            if not Sdf.CopySpec(layer,src_path,layer,dest):raise RuntimeError('Could not add fog emitter.')
            created.append(dest)
            p=stage.GetPrimAtPath(dest)
            attr(p,'position').Set(Gf.Vec3f(x,positions[2][1],positions[2][2]))
            attr(p,'enabled').Set(True)
        root.SetCustomDataByKey(MARK,True)
        print('Fog extended across the mountain-front shot using 11 matching distant emitters. Scene not saved.')
        print('Flow fills the new edges gradually; allow a warm-up before recording.')
    except Exception:
        for path in reversed(created):stage.RemovePrim(path)
        for a,old,value in reversed(edits):a.Set(old)
        root.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before extending the fog.')
    apply(omni.usd.get_context().get_stage())
