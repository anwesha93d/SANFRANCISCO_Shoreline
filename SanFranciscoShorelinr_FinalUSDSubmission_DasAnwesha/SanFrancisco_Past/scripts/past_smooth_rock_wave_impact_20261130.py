"""Smooth the breaking-water effect in the open past scene."""
from pathlib import Path
import math
from pxr import Gf, Usd, UsdGeom, Vt

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open the past scene first.')
    if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer():raise RuntimeError('Select the root layer first.')
    wash=stage.GetPrimAtPath('/Past_Shore_Wash_20261130/AnimatedRockWash')
    crest=stage.GetPrimAtPath('/Past_Rock_Wave_Impact_20261130/AnimatedCrests')
    texture=stage.GetPrimAtPath('/Past_Rock_Wave_Impact_20261130/Looks/BreakingWater/Texture')
    if not wash or not crest or not texture:raise RuntimeError('The shoreline wave effect is missing.')
    source=UsdGeom.Mesh(wash).GetPointsAttr().Get(Usd.TimeCode(0))
    points=UsdGeom.Mesh(crest).GetPointsAttr()
    if not source or len(source)!=len(points.Get(Usd.TimeCode(0))) or len(source)%6:
        raise RuntimeError('Unexpected shoreline geometry.')
    segments=[]
    for i in range(0,len(source),6):
        a,b,o=source[i],source[i+1],source[i+4]
        dx,dz=o[0]-a[0],o[2]-a[2]; length=math.hypot(dx,dz)
        if length<1: raise RuntimeError('Unexpected shoreline segment.')
        segments.append((a,b,dx/length,dz/length,a[0]*.00065+a[2]*.00052))
    def sample(frame):
        out=[]
        for a,b,dx,dz,phase in segments:
            pulse=max(0.,math.sin(2*math.pi*frame/240.+phase))**2
            reach=40.+100.*pulse
            for distance in (0.,reach*.42,reach):
                for p in (a,b):out.append(Gf.Vec3f(p[0]+dx*distance,p[1]+2.,p[2]+dz*distance))
        return Vt.Vec3fArray(out)
    before=[(t,points.Get(Usd.TimeCode(t))) for t in points.GetTimeSamples()]
    try:
        points.Set(sample(0))
        for frame in range(0,801,20):points.Set(sample(frame),Usd.TimeCode(frame))
        texture.GetAttribute('inputs:scale').Set(Gf.Vec4f(1,1,1,1.15))
        print('Smoothed wave impacts into animated shoreline surges. Scene not saved.')
    except Exception:
        for t,val in before:points.Set(val,Usd.TimeCode(t))
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
