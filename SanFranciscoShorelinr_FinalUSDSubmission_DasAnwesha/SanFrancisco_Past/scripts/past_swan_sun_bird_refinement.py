"""Refine the current past scene. Run paused with the desired close view active."""
import importlib.util
import math
from pathlib import Path
from pxr import Gf, Usd, UsdGeom, Vt

ROOT='/Past_Cinematic_Swans_20261129'
WILD='/Past_Wildlife_And_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'
MARK='/Past_Swan_Sun_Bird_Refinement_20261129'

def require(stage, path):
    p=stage.GetPrimAtPath(path)
    if not p: raise RuntimeError('Missing scene item: '+path)
    return p

def keys(attr):
    if not attr or attr.GetConnections(): raise RuntimeError('Missing or connected animation property.')
    return [(t,attr.Get(Usd.TimeCode(t))) for t in attr.GetTimeSamples()]

def replace(attr, data):
    for t in attr.GetTimeSamples(): attr.ClearAtTime(t)
    for t,value in data:
        if value is None or not attr.Set(value,Usd.TimeCode(t)):
            raise RuntimeError('Could not update '+str(attr.GetPath()))

def apply(stage, view, projection):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open the past scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer before running.')
    if stage.GetPrimAtPath(MARK):
        print('This update is already present; it was not applied twice.'); return
    start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode()
    if abs(start)>0.001 or abs(end-400)>0.001:
        raise RuntimeError('Expected the existing 0–400 timeline; no changes made.')
    if view is None or projection is None:
        raise RuntimeError('The active viewport camera is unavailable. Frame the close shoreline view and try again.')
    def project(point):
        q=Gf.Vec4d(*point,1.)*view*projection
        if q[3]<=0: return None
        return (q[0]/q[3],q[1]/q[3])
    helper_path=Path(__file__).resolve().parent/'past_cinematic_sun_swans_fog.py'
    if not helper_path.is_file(): raise RuntimeError('The previous cinematic swan script is missing.')
    spec=importlib.util.spec_from_file_location('past_surface_helper',str(helper_path))
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    bounds=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'])
    wb=bounds.ComputeWorldBound(require(stage,OCEAN+'/Water')).ComputeAlignedRange()
    if wb.IsEmpty(): raise RuntimeError('The water surface could not be measured.')
    sea=wb.GetMax()[1]
    world=require(stage,'/World');front=[];mount=[]
    for p in world.GetChildren():
        if p.GetName().startswith('Gardening__Park__Landscape'):
            b=bounds.ComputeWorldBound(p).ComputeAlignedRange()
            if not b.IsEmpty():front.append((b,helper.surface_sampler(stage,p,0)))
        elif p.GetName().startswith('Hero_Mountain'):
            b=bounds.ComputeWorldBound(p).ComputeAlignedRange()
            if not b.IsEmpty():mount.append(b)
    if not front or not mount: raise RuntimeError('Load the shoreline and mountains first.')
    def height(x,z):
        hits=[]
        for box,fn in front:
            lo,hi=box.GetMin(),box.GetMax()
            if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
                v=fn(x,z)
                if v is not None:hits.append(v)
        return max(hits) if hits else None
    walking=require(stage,ROOT+'/WalkingSwan'); water=require(stage,ROOT+'/WaterSwan')
    wm=walking.GetAttribute('xformOp:translate'); wturn=walking.GetAttribute('xformOp:rotateY')
    old=keys(wm)
    if len(old)<2: raise RuntimeError('The walking swan route is missing.')
    center=sum((v[0] for _,v in old))/len(old); zcenter=sum((v[2] for _,v in old))/len(old)
    route=[]
    for t,v in old:
        x=center+(v[0]-center)*.38;z=zcenter+(v[2]-zcenter)*.38
        y=height(x,z)
        if y is None or y<sea+4: raise RuntimeError('The shorter walking route crosses a gap; no changes made.')
        route.append((2*t,Gf.Vec3d(x,y+1,z)))
    water_choices=[]
    lo,hi=wb.GetMin(),wb.GetMax()
    for dist in (450,650,900,1200,1600,2100,2700,3300,4000,5000,6500,8500,11000):
        for degrees in range(0,360,15):
            x=center+dist*math.cos(math.radians(degrees));z=zcenter+dist*math.sin(math.radians(degrees))
            if not (lo[0]+250<x<hi[0]-250 and lo[2]+250<z<hi[2]-250):continue
            q=project((x,sea+65,z))
            if not q or abs(q[0])>4 or abs(q[1])>4:continue
            # Check a generous footprint so the spread wings are clear of land.
            if any((h is not None and h>sea-12) for h in
                   (height(x+dx,z+dz) for dx,dz in ((0,0),(-150,0),(150,0),(0,-150),(0,150)))):continue
            in_frame=(-.82<q[0]<.55 and -.62<q[1]<.32)
            score=(0 if in_frame else 100)+(q[0]+.32)**2+2*(q[1]+.20)**2+dist/100000.
            water_choices.append((score,x,z,in_frame))
    if water_choices:
        _,wx,wz,water_in_frame=min(water_choices)
    else:
        # Keep the original position if no safe water footprint was found;
        # the other requested changes can still be applied.
        v=water.GetAttribute('xformOp:translate').Get(Usd.TimeCode(0))
        if v is None:raise RuntimeError('The water swan position is unavailable.')
        wx,wz,water_in_frame=v[0],v[2],False
    models=[require(stage,ROOT+'/'+name+'/Model') for name in ('WalkingSwan','WaterSwan')]
    animations=[]
    for m in models:
        anim=next((p for p in Usd.PrimRange(m) if p.GetTypeName()=='SkelAnimation'),None)
        if not anim: raise RuntimeError('A swan rig is missing.')
        attrs=[anim.GetAttribute(n) for n in ('rotations','translations','scales')]
        data=[keys(a) for a in attrs]
        if len(data[0])<2:raise RuntimeError('A swan animation is incomplete.')
        animations.append((anim,attrs,data))
    # Try several flight locations above the mountain tops. A close view cannot
    # always contain an entire broad orbit, so rank partial visibility instead
    # of rejecting the whole update when one part of the orbit leaves frame.
    top=max(b.GetMax()[1] for b in mount)
    birds=[require(stage,WILD+'/Gull_%d'%i) for i in range(1,5)]
    first=birds[0].GetAttribute('xformOp:translate');oldbird=keys(first)
    if not oldbird:raise RuntimeError('Bird flight animation is missing.')
    cx=sum(v[0] for _,v in oldbird)/len(oldbird);cz=sum(v[2] for _,v in oldbird)/len(oldbird)
    flight=[]
    for dx in (0.,-1200.,1200.,-3000.,3000.,-5000.,5000.):
        for dz in (0.,-2000.,2000.,-5000.,5000.,-10000.,10000.):
            for radius in (1800.,1400.,1000.,700.):
                for y in (top+120.,top+350.,top+700.):
                    pts=[(cx+dx+radius*math.cos(2*math.pi*j/24),y,cz+dz+220*math.sin(2*math.pi*j/24)) for j in range(24)]
                    projected=[project(p) for p in pts]
                    visible=[q for q in projected if q and -.9<q[0]<.9 and -.15<q[1]<.78]
                    spread=(max(q[0] for q in visible)-min(q[0] for q in visible)) if len(visible)>1 else 0.
                    # Visibility dominates, with a preference for a wider pass.
                    score=len(visible)*3+min(spread,1.5)*8-(abs(dx)+abs(dz))/40000.
                    flight.append((score,len(visible),radius,y,cx+dx,cz+dz))
    _,visible_count,radius,alt,cx,cz=max(flight)
    sun=keys(require(stage,'/Environment/DistantLight').GetAttribute('xformOp:rotateXYZ'))
    sky=keys(require(stage,'/Environment/Sky').GetAttribute('xformOp:rotateXYZ'))
    if not sun or not sky:raise RuntimeError('The existing moving sun or sky was not found.')
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        stage.SetEndTimeCode(800)
        for path,data in (('/Environment/DistantLight',sun),('/Environment/Sky',sky)):
            replace(require(stage,path).GetAttribute('xformOp:rotateXYZ'),[(t*2,v) for t,v in data])
        replace(wm,route)
        # Avoid sharp 180-degree pivots on the short, relaxed shoreline path.
        heading=keys(wturn);replace(wturn,[(t*2,heading[0][1]) for t,_ in heading])
        for index,(anim,attrs,sets) in enumerate(animations):
            joint_names=[str(j).lower() for j in anim.GetAttribute('joints').Get()]
            ref=sets[0][0][1]
            for kind,(a,data) in enumerate(zip(attrs,sets)):
                if len(data)<2: continue
                out=[]
                for t,value in data:
                    if index==0 and kind==0:
                        values=list(value)
                        for i,name in enumerate(joint_names):
                            if any(n in name for n in ('thigh','shin','tarsus','toes')):
                                values[i]=Gf.Slerp(.40,ref[i],value[i])
                        value=Vt.QuatfArray(values)
                    out.append((2*t,value))
                replace(a,out)
        wmove=water.GetAttribute('xformOp:translate');oldwater=keys(wmove)
        if not oldwater: raise RuntimeError('The water swan has no motion control.')
        y0=oldwater[0][1][1]
        replace(wmove,[(2*t,Gf.Vec3d(wx,sea-42.+max(-1.,min(1.,v[1]-y0)),wz)) for t,v in oldwater])
        UsdGeom.Imageable(water).MakeVisible()
        UsdGeom.Imageable(models[1]).MakeVisible()
        for i,bird in enumerate(birds):
            a=bird.GetAttribute('xformOp:translate'); heading=bird.GetAttribute('xformOp:rotateY')
            w=[require(stage,str(bird.GetPath())+'/Wing_'+side).GetAttribute('xformOp:rotateX:flight') for side in ('Left','Right')]
            positions=[];turns=[];wing1=[];wing2=[];previous=None
            for j in range(161):
                t=j*5.;q=j/160.;angle=2*math.pi*q+i*.16
                positions.append((t,Gf.Vec3d(cx+radius*math.cos(angle),alt+i*15+12*math.sin(angle),cz+220*math.sin(angle))))
                h=math.degrees(math.atan2(-220*math.cos(angle),-radius*math.sin(angle)))
                if previous is not None:
                    while h-previous>180:h-=360
                    while h-previous< -180:h+=360
                previous=h;turns.append((t,float(h)))
                flap=18*math.sin(2*math.pi*8*q+i*.7)
                wing1.append((t,float(flap)));wing2.append((t,float(-flap)))
            for a,data in ((a,positions),(heading,turns),(w[0],wing1),(w[1],wing2)):replace(a,data)
        shader=require(stage,OCEAN+'/Looks/Ocean/Shader')
        for n in ('inputs:level_progressive_v_motion','inputs:waves_phase'):
            a=shader.GetAttribute(n);data=keys(a)
            if data:
                # Repeat the gentle existing water cycle over the second half.
                replace(a,data+[(t+400,v) for t,v in data if t>0])
        print('Updated: 800 frames, slower sun, gentler walking, water swan placement, and wider bird flight. Scene not saved.')
        print('Water swan location:',round(wx),round(wz),'Flight width:',round(radius*2))
        if not water_in_frame:
            print('Note: no suitable water swan position was found inside this camera view; widen or adjust the view to inspect it.')
        if visible_count<12:
            print('Note: the complete bird flight does not fit this camera view; check it during playback.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the original scene. Do not save.')
        raise

if __name__=='__main__':
    import omni.timeline,omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    vp=get_active_viewport()
    if not vp:raise RuntimeError('Open and frame the desired shoreline viewport first.')
    apply(omni.usd.get_context().get_stage(),vp.view,vp.projection)
