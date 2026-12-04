"""Give the present sailboat a safe looping course and add distant flying gulls.

Run with playback paused and a wide waterfront view active. Boat height
continues to follow the existing 2026 water animation. Boat travel, bobbing
and gull flight are illustrative keyframes, not physics simulation.
"""
from pathlib import Path
import math
from pxr import Usd,UsdGeom,Sdf,Gf

ROOT='/World/Present_Shore_Life_2026'
BOAT=ROOT+'/Sailboat'
FLOCK=ROOT+'/Flying_Gulls_2026'
WATER='/World/Present_Water/Water_Surface'
BOARD='/World/Present_Water_Story_2026/Floating_Display'
BRIDGE='/World/Golden_Gate_Bridge_Connected'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
ROCKS=('Moss_Rock_06_Free_Rock_Pack_Vol_01','Moss_Rock_06_Free_Rock_Pack_Vol_02','Moss_Rock_14_Free_Rock_Pack_Vol','Moss_Rock_06_Free_Rock_Pack_Vol_04')

def projection(view,proj,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*proj
    if q[3]<=1e-8:return None
    return (float(q[0]/q[3]),float(q[1]/q[3]))

def view_matrices(stage,viewport):
    try:
        if viewport is None:raise ValueError('No viewport')
        view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
        if abs(view.GetDeterminant())<1e-10 or abs(proj.GetDeterminant())<1e-10:raise ValueError('Invalid view')
        return view,proj
    except Exception:
        p=stage.GetPrimAtPath('/Present_Foundation_Camera')
        if not p:raise RuntimeError('An active waterfront viewport was not found.')
        camera=UsdGeom.Camera(p).GetCamera(Usd.TimeCode(0));camera.transform=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p)
        return camera.frustum.ComputeViewMatrix(),camera.frustum.ComputeProjectionMatrix()

def contains_expanded(box,x,z,margin):
    a,b=box.GetMin(),box.GetMax()
    return a[0]-margin<x<b[0]+margin and a[2]-margin<z<b[2]+margin

def course_point(x0,z0,t,rx,rz):
    phase=2*math.pi*t/660.0
    return x0-rx*(1-math.cos(phase)),z0-rz*math.sin(phase)

def select_course(x0,z0,y0,obstacles,waterbox,view,proj,margin):
    w0,w1=waterbox.GetMin(),waterbox.GetMax()
    # The bridge is intentionally compressed in this scene. Place the real-
    # sized boat farther across the bay so its apparent scale suits the view.
    bridgebox,boardbox=obstacles[0],obstacles[1];ba,bb=boardbox.GetMin(),boardbox.GetMax()
    boardpoints=[projection(view,proj,Gf.Vec3d(x,y,z)) for x in (ba[0],bb[0]) for y in (ba[1],bb[1]) for z in (ba[2],bb[2])]
    boardrect=(min(p[0] for p in boardpoints),max(p[0] for p in boardpoints),min(p[1] for p in boardpoints),max(p[1] for p in boardpoints)) if all(boardpoints) else None
    origins=[(bridgebox.GetMin()[0]-depth,z0+offset) for depth in (3200.,2200.,4200.,1400.,5000.) for offset in (0.,-400.,400.,-800.,800.,-1200.,1200.,-1600.,1600.)]
    origins += [(x0,z0)]+[(x0+dx,z0+dz) for dx in (0.,-400.,-800.,-1200.,400.,800.) for dz in (-400.,400.,-800.,800.,-1200.,1200.,0.) if dx or dz]
    for startx,startz in origins:
        choices=[]
        for rx in (550.,500.,450.,400.,350.):
            for rz in (650.,600.,550.,500.,450.,400.):
                # Avoid an implausibly tight turn for a roughly five-metre boat.
                if min(rx*rx/rz,rz*rz/rx)<350:continue
                inside=0;safe=True
                for t in range(0,661,6):
                    x,z=course_point(startx,startz,t,rx,rz)
                    if not(w0[0]+margin<x<w1[0]-margin and w0[2]+margin<z<w1[2]-margin):safe=False;break
                    if any(contains_expanded(box,x,z,margin) for box in obstacles):safe=False;break
                    p=projection(view,proj,Gf.Vec3d(x,y0+160,z))
                    if p and -.92<p[0]<.92 and -.90<p[1]<.90:
                        # Keep the boat's screen-space footprint off the data
                        # display, not just physically separated in 3D.
                        corners=[projection(view,proj,Gf.Vec3d(x+xx,y0+yy,z+zz)) for xx in (-margin,margin) for yy in (0,430) for zz in (-margin,margin)]
                        if not all(corners):continue
                        rect=(min(v[0] for v in corners),max(v[0] for v in corners),min(v[1] for v in corners),max(v[1] for v in corners))
                        overlaps=boardrect and rect[0]<boardrect[1]+.025 and rect[1]>boardrect[0]-.025 and rect[2]<boardrect[3]+.025 and rect[3]>boardrect[2]-.025
                        if not overlaps:inside+=1
                if safe:
                    ratio=inside/111.0
                    if ratio>=.80:choices.append((rx*rz,ratio,rx,rz))
        if choices:
            _,_,rx,rz=max(choices,key=lambda item:(item[0],item[1]));return startx,startz,rx,rz
    raise RuntimeError('No clear sailboat course fits this view. Frame the wide waterfront and try again.')

def choose_sky_anchor(stage,view,proj,bridgebox,citybox):
    bridge_min,bridge_max=bridgebox.GetMin(),bridgebox.GetMax()
    skybase=max(bridge_max[1]+500,citybox.GetMax()[1]+180)
    choices=[]
    for distance in (900,1700,2600,3800):
        x=bridge_min[0]-distance
        z=bridge_min[2]+900
        while z<bridge_max[2]-900:
            for dy in (0,200,400,600,800):
                y=skybase+dy
                # Bounds include formation, wing span and the full looping path.
                projected=[projection(view,proj,Gf.Vec3d(x+xx,y+yy,z+zz)) for xx in (-400,400) for yy in (-180,180) for zz in (-850,850)]
                if not all(projected):continue
                x0=min(p[0] for p in projected);x1=max(p[0] for p in projected);y0=min(p[1] for p in projected);y1=max(p[1] for p in projected);cx=(x0+x1)/2;cy=(y0+y1)/2;width=x1-x0
                if x0<-.92 or x1>.92 or y0<.23 or y1>.91 or not(.10<width<.72):continue
                choices.append((abs(cx+.03)+.7*abs(cy-.57)+.3*abs(width-.35),x,y,z))
            z+=400
    if not choices:raise RuntimeError('Could not place the gulls safely in the sky from this view. Frame the wide waterfront and try again.')
    _,x,y,z=min(choices,key=lambda item:item[0]);return Gf.Vec3d(x,y,z)

def run(stage,viewport=None):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(FLOCK):raise RuntimeError('The moving boat and gulls have already been added.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimetre present scene.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode())!=(0,660):raise RuntimeError('The 2026 timeline differs from the expected scene.')
    world=stage.GetPrimAtPath('/World');boat=stage.GetPrimAtPath(BOAT);water=stage.GetPrimAtPath(WATER);board=stage.GetPrimAtPath(BOARD);bridge=stage.GetPrimAtPath(BRIDGE);shore=stage.GetPrimAtPath(SIDEWALK);city=stage.GetPrimAtPath('/SanFrancisco_City_Backdrop')
    if not all([world,boat,water,board,bridge,shore,city]):raise RuntimeError('The sailboat, water, bridge, display, shoreline or skyline is missing.')
    stage.Load(boat.GetPath());stage.Load(bridge.GetPath());stage.Load(shore.GetPath())
    move=boat.GetAttribute('xformOp:translate');yaw=boat.GetAttribute('xformOp:rotateY');scale=boat.GetAttribute('xformOp:scale');keys=move.GetTimeSamples() if move else []
    if not all([move,yaw,scale]) or len(keys)<20 or yaw.GetTimeSamples() or scale.GetTimeSamples():raise RuntimeError('The sailboat transform is not the expected original setup.')
    first=move.Get(Usd.TimeCode(0));last=move.Get(Usd.TimeCode(660))
    if first is None or last is None or math.hypot(last[0]-first[0],last[2]-first[2])>1e-4:raise RuntimeError('The sailboat already has a different travel path.')
    gull_asset=project/'assets'/'Present_Seagull_2026.usda';boat_asset=project/'assets'/'Present_Sailboat_2026.usda'
    if not gull_asset.is_file() or not boat_asset.is_file():raise RuntimeError('The gull or existing sailboat asset is missing from the assets folder.')
    gullstage=Usd.Stage.Open(str(gull_asset),load=Usd.Stage.LoadAll);boatstage=Usd.Stage.Open(str(boat_asset),load=Usd.Stage.LoadAll)
    if not gullstage or not gullstage.GetDefaultPrim() or gullstage.GetDefaultPrim().GetName()!='Gull' or not boatstage or not boatstage.GetDefaultPrim():raise RuntimeError('The gull or sailboat asset is invalid.')
    assetbox=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(boatstage.GetDefaultPrim()).ComputeAlignedBox()
    if assetbox.IsEmpty() or not 500<assetbox.GetSize()[0]<900:raise RuntimeError('Unexpected source sailboat size.')
    # A five metre sailboat is a modest size beside the human-scale walkway.
    newscale=500.0/assetbox.GetSize()[0];radius=math.hypot(assetbox.GetSize()[0]/2,assetbox.GetSize()[2]/2)*newscale+25
    xf=UsdGeom.XformCache(Usd.TimeCode(0));wm=xf.GetLocalToWorldTransform(world);origin=wm.Transform(first);axes=(Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1))
    if any((wm.TransformDir(v)-v).GetLength()>1e-6 for v in axes):raise RuntimeError('The world transform has changed; no changes made.')
    boxes=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);waterbox=boxes.ComputeWorldBound(water).ComputeAlignedBox();bridgebox=boxes.ComputeWorldBound(bridge).ComputeAlignedBox();boardbox=boxes.ComputeWorldBound(board).ComputeAlignedBox();shorebox=boxes.ComputeWorldBound(shore).ComputeAlignedBox();citybox=boxes.ComputeWorldBound(city).ComputeAlignedBox()
    if any(box.IsEmpty() for box in (waterbox,bridgebox,boardbox,shorebox,citybox)):raise RuntimeError('Could not measure the waterfront geometry.')
    obstacles=[bridgebox,boardbox,shorebox]
    for name in ROCKS:
        p=stage.GetPrimAtPath('/World/'+name)
        if p and p.IsActive() and UsdGeom.Imageable(p).ComputeVisibility()!='invisible':
            stage.Load(p.GetPath());r=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedBox()
            if not r.IsEmpty():obstacles.append(r)
    view,proj=view_matrices(stage,viewport);startx,startz,rx,rz=select_course(origin[0],origin[2],origin[1],obstacles,waterbox,view,proj,radius)
    anchor=choose_sky_anchor(stage,view,proj,bridgebox,citybox);inverse=wm.GetInverse();original={t:move.Get(Usd.TimeCode(t)) for t in keys};snapshot=layer.ExportToString()
    try:
        scale.Set(Gf.Vec3f(newscale,newscale,newscale))
        last_heading=None
        for t in keys:
            phase=2*math.pi*t/660.;x,z=course_point(startx,startz,t,rx,rz);old=original[t];wp=Gf.Vec3d(x,wm.Transform(old)[1],z);loc=inverse.Transform(wp);move.Set(type(old)(loc[0],old[1],loc[2]),Usd.TimeCode(t))
            vx=-rx*math.sin(phase);vz=-rz*math.cos(phase);heading=math.degrees(math.atan2(-vz,vx))
            if last_heading is not None:heading=last_heading+(heading-last_heading+180)%360-180
            yaw.Set(float(heading),Usd.TimeCode(t));last_heading=heading
        move.Set(move.Get(Usd.TimeCode(0)));yaw.Set(float(yaw.Get(Usd.TimeCode(0))))
        boat.CreateAttribute('userProperties:course',Sdf.ValueTypeNames.String,custom=True).Set('Slow, closed illustrative sailing course; Y, bob and roll retain the existing water-level animation.')
        flock=UsdGeom.Xform.Define(stage,FLOCK);fly=flock.AddTranslateOp();turn=flock.AddRotateYOp(opSuffix='flightDirection')
        offsets=[(-130,0,-170),(-35,65,10),(100,-40,165),(-170,105,220)];sizes=(1.,.92,1.08,.87)
        wings=[]
        for i,(position,size) in enumerate(zip(offsets,sizes)):
            bird=UsdGeom.Xform.Define(stage,FLOCK+'/Gull_%02d'%i);bird.GetPrim().GetReferences().AddReference('./assets/Present_Seagull_2026.usda');bird.AddTranslateOp().Set(Gf.Vec3d(*position));bird.AddScaleOp().Set(Gf.Vec3f(size,size,size))
            left=stage.GetPrimAtPath(str(bird.GetPath())+'/Wing_Left');right=stage.GetPrimAtPath(str(bird.GetPath())+'/Wing_Right')
            if not left or not right:raise RuntimeError('The gull wing geometry could not be loaded.')
            wings.append((UsdGeom.Xformable(left).AddRotateXOp(opSuffix='wingbeat'),UsdGeom.Xformable(right).AddRotateXOp(opSuffix='wingbeat')))
        last_heading=None
        for t in range(0,661,3):
            phase=2*math.pi*t/660.;wp=Gf.Vec3d(anchor[0]-150*(1-math.cos(phase)),anchor[1]+18*math.sin(2*phase),anchor[2]-550*math.sin(phase));fly.Set(inverse.Transform(wp),Usd.TimeCode(t))
            vx=-150*math.sin(phase);vz=-550*math.cos(phase);heading=math.degrees(math.atan2(-vz,vx))
            if last_heading is not None:heading=last_heading+(heading-last_heading+180)%360-180
            turn.Set(float(heading),Usd.TimeCode(t));last_heading=heading
            for i,(left,right) in enumerate(wings):
                amount=10+24*math.sin(2*math.pi*t/33.+i*.9);left.Set(float(amount),Usd.TimeCode(t));right.Set(float(-amount),Usd.TimeCode(t))
        fly.Set(fly.Get(Usd.TimeCode(0)));turn.Set(float(turn.Get(Usd.TimeCode(0))))
        for left,right in wings:left.Set(float(left.Get(Usd.TimeCode(0))));right.Set(float(right.Get(Usd.TimeCode(0))))
        prim=stage.GetPrimAtPath(FLOCK);prim.CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Four lightweight seagulls on a subtle looping backdrop flight. Wingbeats and flight are illustrative, not physics simulation.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot):raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Sailboat resized to about 5 m and given a gentle collision-checked looping course.')
    print('Four distant gulls now fly with staggered wingbeats. Existing water height, boat bob, graph and timeline are preserved.')
    print('Play and review the full loop and camera view before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage(),get_active_viewport())
