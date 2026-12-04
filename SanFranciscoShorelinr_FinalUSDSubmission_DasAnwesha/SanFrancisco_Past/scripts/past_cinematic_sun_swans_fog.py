"""Animate the sun, raise birds, make swan actions, and restore gentle Flow.

Run paused in the past scene with its foreground view visible in the viewport.
The walking swan is placed using the actual foreground mesh; no landscape or
historical sea-level data is changed. Flow is live and needs warm-up.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT='/Past_Cinematic_Swans_20261129'
WILD='/Past_Wildlife_And_Fog_20261129'
FLOW='/Past_White_Flow_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'
ASSETS=Path(__file__).resolve().parent.parent/'assets'/'rigged_swan'

def need(s,path):
    p=s.GetPrimAtPath(path)
    if not p:raise RuntimeError('Missing scene item: '+str(path))
    return p

def surface_sampler(stage,root,time):
    import numpy as np
    cache=UsdGeom.XformCache(Usd.TimeCode(time));parts=[]
    for p in Usd.PrimRange(root):
        if not p.IsA(UsdGeom.Mesh):continue
        mesh=UsdGeom.Mesh(p);points=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();indices=mesh.GetFaceVertexIndicesAttr().Get()
        if not points or not counts or any(n!=3 for n in counts):continue
        arr=np.asarray(points,dtype=np.float64);matrix=np.asarray(cache.GetLocalToWorldTransform(p),dtype=np.float64)
        vertices=arr@matrix[:3,:3]+matrix[3,:3];tri=vertices[np.asarray(indices,dtype=np.int32).reshape((-1,3))]
        a=tri[:,0];e1=tri[:,1]-a;e2=tri[:,2]-a;den=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0]
        valid=np.abs(den)>1.e-6
        parts.append((a,e1,e2,den,valid,tri[:,:,0].min(axis=1),tri[:,:,0].max(axis=1),tri[:,:,2].min(axis=1),tri[:,:,2].max(axis=1)))
    if not parts:raise RuntimeError('The foreground landscape mesh is not loaded or is not triangulated.')
    def sample(x,z):
        best=None
        for a,e1,e2,den,valid,minx,maxx,minz,maxz in parts:
            mask=valid&(x>=minx)&(x<=maxx)&(z>=minz)&(z<=maxz)
            idx=np.nonzero(mask)[0]
            if not len(idx):continue
            aa=a[idx];one=e1[idx];two=e2[idx];d=den[idx]
            u=((x-aa[:,0])*two[:,2]-(z-aa[:,2])*two[:,0])/d;v=(one[:,0]*(z-aa[:,2])-one[:,2]*(x-aa[:,0]))/d
            hit=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
            yy=aa[hit,1]+u[hit]*one[hit,1]+v[hit]*two[hit,1]
            if len(yy):best=max(float(yy.max()),best if best is not None else -1.e30)
        return best
    return sample

def apply(stage,settings,camera_path=None):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate past scene first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):print('The cinematic swan and sunlight update is already installed.');return None
    wing_asset=ASSETS/'rigged_swan_spread.usdc';walk_asset=ASSETS/'rigged_swan_walk_loop.usdc'
    if not wing_asset.is_file() or not walk_asset.is_file():raise RuntimeError('The rigged swan assets are missing.')
    water=need(stage,OCEAN+'/Water');sun=need(stage,'/Environment/DistantLight');flow=need(stage,FLOW)
    swans=[need(stage,WILD+'/Swan_%d'%i) for i in (1,2)];gulls=[need(stage,WILD+'/Gull_%d'%i) for i in range(1,5)]
    rot=sun.GetAttribute('xformOp:rotateXYZ')
    if not rot or rot.GetTimeSamples() or rot.GetConnections():raise RuntimeError('Sun rotation is already animated; no changes made.')
    base=rot.Get();start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
    if base is None or end<=start:raise RuntimeError('Invalid sunlight or timeline.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);wb=cache.ComputeWorldBound(water).ComputeAlignedRange()
    if wb.IsEmpty():raise RuntimeError('Cannot determine the water surface.')
    sea=float(wb.GetMax()[1]);world=need(stage,'/World');candidates=[]
    for p in world.GetChildren():
        if p.GetName().startswith('Gardening__Park__Landscape'):
            b=cache.ComputeWorldBound(p).ComputeAlignedRange()
            if not b.IsEmpty():candidates.append((p,b))
    if not candidates:raise RuntimeError('Foreground landscape is not loaded.')
    camera=stage.GetPrimAtPath(str(camera_path)) if camera_path else None
    frustum=UsdGeom.Camera(camera).GetCamera(Usd.TimeCode(start)).frustum if camera and camera.IsA(UsdGeom.Camera) else None
    def project(p):
        if not frustum:return None
        q=Gf.Vec4d(p[0],p[1],p[2],1.)*frustum.ComputeViewMatrix()*frustum.ComputeProjectionMatrix()
        return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
    def score(box):
        lo,hi=box.GetMin(),box.GetMax();center=(lo+hi)*.5;point=project(center)
        if point and -1.1<point[0]<1.1 and -1.1<point[1]<1.1:return 1e9-((point[0]-.35)**2+(point[1]+.25)**2)*1e8
        return (hi[0]-lo[0])*(hi[2]-lo[2])
    target,bounds=max(candidates,key=lambda v:score(v[1]));samplers=[(b,surface_sampler(stage,p,start)) for p,b in candidates]
    def sample(x,z):
        heights=[]
        for box,fn in samplers:
            mn,mx=box.GetMin(),box.GetMax()
            if mn[0]<=x<=mx[0] and mn[2]<=z<=mx[2]:
                h=fn(x,z)
                if h is not None:heights.append(h)
        return max(heights) if heights else None
    lo,hi=bounds.GetMin(),bounds.GetMax();choices=[]
    for ix in range(1,6):
        for iz in range(1,6):
            x=lo[0]+(hi[0]-lo[0])*ix/6.;z=lo[2]+(hi[2]-lo[2])*iz/6.;y=sample(x,z)
            if y is None or y<sea+12:continue
            a,b=sample(x-70,z),sample(x+70,z)
            if a is None or b is None or max(abs(a-y),abs(b-y))>38:continue
            view=project((x,y,z))
            if frustum and (not view or not (-.8<view[0]<.85 and -.8<view[1]<.6)):continue
            value=((view[0]-.35)**2+(view[1]+.32)**2) if view else abs(x-(lo[0]+hi[0])*.5)/max(hi[0]-lo[0],1)
            choices.append((value,x,z))
    if not choices:raise RuntimeError('No suitable visible foreground walking surface found; point the viewport toward the foreground and try again.')
    _,x,z=min(choices);land_heights=[]
    for j in range(41):
        q=j/40.;xx=x-60*math.cos(2*math.pi*q);h=sample(xx,z)
        if h is None or h<sea+4:raise RuntimeError('The selected walking path crosses water or a gap; change the viewport slightly and retry.')
        land_heights.append(h)
    water_choices=[]
    for dist in (250,450,700,1000,1500):
        for angle in range(0,360,30):
            wx=x+dist*math.cos(math.radians(angle));wz=z+dist*math.sin(math.radians(angle));h=sample(wx,wz)
            if h is not None and h>sea:continue
            if not (wb.GetMin()[0]+100<wx<wb.GetMax()[0]-100 and wb.GetMin()[2]+100<wz<wb.GetMax()[2]-100):continue
            view=project((wx,sea,wz))
            if frustum and (not view or not (-.9<view[0]<.9 and -.85<view[1]<.7)):continue
            cost=dist+(abs(view[0]+.10)*100 if view else 0);water_choices.append((cost,wx,wz))
    if not water_choices:raise RuntimeError('No nearby visible open water was found for the wing-spreading swan.')
    _,wx,wz=min(water_choices)
    sim=FLOW+'/flowSimulate';cloud=FLOW+'/flowRender/rayMarch/cloud';channel=FLOW+'/flowSimulate/advection/smoke'
    clear=need(stage,sim).GetAttribute('forceClear')
    if not clear or clear.GetTimeSamples():raise RuntimeError('Flow reset is unavailable or animated.')
    old_settings=settings.get('/rtx/flow/enabled');before=layer.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,ROOT)
        for i,p in enumerate(swans):UsdGeom.Imageable(p).MakeInvisible()
        for p in gulls:
            a=p.GetAttribute('xformOp:translate');keys=a.GetTimeSamples();values=[a.Get(t) for t in keys]
            if not keys:raise RuntimeError('A gull has no flight animation.')
            for t,v in zip(keys,values):a.Set(Gf.Vec3d(v[0],v[1]+300.,v[2]),Usd.TimeCode(t))
        for j in range(9):
            t=start+(end-start)*j/8.;wave=math.sin(2*math.pi*j/8.)
            rot.Set(Gf.Vec3f(base[0]+3.*wave,base[1]+2.*wave,base[2]),Usd.TimeCode(t))
        for name,asset in (('WaterSwan',wing_asset),('WalkingSwan',walk_asset)):
            p=UsdGeom.Xform.Define(stage,ROOT+'/'+name);move=p.AddTranslateOp();heading=p.AddRotateYOp()
            model=UsdGeom.Xform.Define(stage,ROOT+'/'+name+'/Model');model.AddRotateXOp().Set(-90.);model.AddScaleOp().Set(Gf.Vec3f(100,100,100));model.GetPrim().GetReferences().AddReference(str(asset).replace('\\','/'))
            for j in range(41):
                q=j/40.;t=start+(end-start)*q
                if name=='WaterSwan':
                    move.Set(Gf.Vec3d(wx,sea-28.+1.2*math.sin(q*4*math.pi),wz),Usd.TimeCode(t));heading.Set(65.,Usd.TimeCode(t))
                else:
                    xx=x-60*math.cos(2*math.pi*q);move.Set(Gf.Vec3d(xx,land_heights[j]+1.,z),Usd.TimeCode(t))
                    if q<.40:angle=90.
                    elif q<.60:angle=90.+180.*(q-.40)/.20
                    elif q<.90:angle=270.
                    else:angle=270.+180.*(q-.90)/.10
                    heading.Set(float(angle),Usd.TimeCode(t))
        for i in range(9):
            p=need(stage,FLOW+'/Bank_%02d'%i);a=p.GetAttribute('smoke')
            if not a or a.GetTimeSamples():raise RuntimeError('Fog emitter is unexpectedly animated.')
            a.Set(.16)
        for path,name,value in ((cloud,'densityMultiplier',.12),(channel,'fade',.25),(sim,'forceSimulate',True),(sim,'simulateWhenPaused',True)):
            a=need(stage,path).GetAttribute(name)
            if not a or a.GetTimeSamples():raise RuntimeError('Fog parameter is unexpectedly animated: '+name)
            a.Set(value)
        settings.set('/rtx/flow/enabled',True);clear.Set(True)
        print('Sun movement, raised gulls, two rigged swans and visible light Flow fog are ready. Scene not saved.')
        print('Walking surface:',target.GetPath(),'water position:',round(wx),round(wz))
        return clear
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        if old_settings is None:settings.destroy_item('/rtx/flow/enabled')
        else:settings.set('/rtx/flow/enabled',old_settings)
        raise

if __name__=='__main__':
    import asyncio,carb.settings,omni.usd,omni.timeline,omni.kit.app
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    camera_path=None
    try:
        from omni.kit.viewport.utility import get_active_viewport
        viewport=get_active_viewport();camera_path=viewport.camera_path if viewport else None
    except Exception:pass
    clear=apply(omni.usd.get_context().get_stage(),carb.settings.get_settings(),camera_path)
    if clear:
        async def release_flow():
            try:
                for _ in range(3):await omni.kit.app.get_app().next_update_async()
            finally:
                if clear.IsValid():clear.Set(False)
            print('Previous fog cleared. Allow the lighter Flow bank to warm before playback.')
        asyncio.ensure_future(release_flow())
