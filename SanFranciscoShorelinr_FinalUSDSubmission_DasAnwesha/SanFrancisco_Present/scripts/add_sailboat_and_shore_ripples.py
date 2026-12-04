"""Add a distant sailboat and restrained present-day shoreline ripples.

Run with playback paused and a wide waterfront view active. The water level,
display readings, pedestrian animation and scene lighting are never retimed.
The sailboat and foam follow the existing water-height animation; their small
bobbing and drift are illustrative, not fluid or buoyancy simulation.
"""
from pathlib import Path
import math,random
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf

ROOT='/World/Present_Shore_Life_2026'
WATER='/World/Present_Water/Water_Surface'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
WALL='/World/Present_Digital_Glass_Wall'
BOARD='/World/Present_Water_Story_2026/Floating_Display'
BRIDGE='/World/Golden_Gate_Bridge_Connected'
ROCKS=('Moss_Rock_06_Free_Rock_Pack_Vol_01','Moss_Rock_06_Free_Rock_Pack_Vol_02','Moss_Rock_14_Free_Rock_Pack_Vol','Moss_Rock_06_Free_Rock_Pack_Vol_04')
BOAT_SCALE=.55

def projection(view,proj,p):
    q=Gf.Vec4d(p[0],p[1],p[2],1)*view*proj
    if q[3]<=1e-8:return None
    return (float(q[0]/q[3]),float(q[1]/q[3]))

def rect(view,proj,points):
    projected=[projection(view,proj,p) for p in points]
    if not all(projected):return None
    return (min(p[0] for p in projected),max(p[0] for p in projected),min(p[1] for p in projected),max(p[1] for p in projected))

def intersects(a,b,pad=0):
    return a[0]<b[1]+pad and a[1]>b[0]-pad and a[2]<b[3]+pad and a[3]>b[2]-pad

def rock_intersections(stage,prim,water_y,wall_z):
    cache=UsdGeom.XformCache(Usd.TimeCode(0));segments=[]
    for meshprim in Usd.PrimRange(prim):
        if not meshprim.IsA(UsdGeom.Mesh):continue
        mesh=UsdGeom.Mesh(meshprim);points=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();ids=mesh.GetFaceVertexIndicesAttr().Get()
        if not points or not counts or not ids:continue
        matrix=cache.GetLocalToWorldTransform(meshprim);world=[matrix.Transform(Gf.Vec3d(p)) for p in points];offset=0
        for count in counts:
            face=ids[offset:offset+count];offset+=count
            for j in range(1,count-1):
                tri=(world[face[0]],world[face[j]],world[face[j+1]]);hits=[]
                for a,b in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):
                    if (a[1]<=water_y<b[1]) or (b[1]<=water_y<a[1]):hits.append(a+(b-a)*((water_y-a[1])/(b[1]-a[1])))
                if len(hits)==2 and (hits[0][2]+hits[1][2])*.5>wall_z:
                    length=math.hypot(hits[1][0]-hits[0][0],hits[1][2]-hits[0][2])
                    if length>.25:segments.append((hits[0],hits[1]))
    return segments

def choose_boat_position(stage,viewport,bridgebox,waterbox,shorebox,board,rockboxes,water_y):
    try:
        if viewport is None:raise ValueError('No active viewport')
        view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
        if abs(view.GetDeterminant())<1e-10 or abs(proj.GetDeterminant())<1e-10:raise ValueError('Invalid camera')
    except Exception:
        camprim=stage.GetPrimAtPath('/Present_Foundation_Camera');camera=UsdGeom.Camera(camprim).GetCamera(Usd.TimeCode(0));camera.transform=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(camprim);view=camera.frustum.ComputeViewMatrix();proj=camera.frustum.ComputeProjectionMatrix()
    xf=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(board)
    boardrect=rect(view,proj,[xf.Transform(Gf.Vec3d(x,y,20)) for x in (-210,210) for y in (127,377)])
    water_min,water_max=waterbox.GetMin(),waterbox.GetMax();bridge_max=bridgebox.GetMax();shore_max=shorebox.GetMax()
    choices=[]
    for dx in (650,1000,1400,1900,2400,3000):
        x=bridge_max[0]+dx
        z=shore_max[2]+500
        while z<water_max[2]-600:
            if not(water_min[0]+500<x<water_max[0]-500):z+=250;continue
            if any(b.GetMin()[0]-350<x<b.GetMax()[0]+350 and b.GetMin()[2]-500<z<b.GetMax()[2]+500 for b in rockboxes):z+=250;continue
            points=[Gf.Vec3d(x+xx*BOAT_SCALE,water_y+yy*BOAT_SCALE,z+zz*BOAT_SCALE) for xx in (-120,120) for yy in (-58,600) for zz in (-360,360)]
            r=rect(view,proj,points)
            if r and r[0]>-.94 and r[1]<.94 and r[2]>-.90 and r[3]<.85:
                width=r[1]-r[0];cx=(r[0]+r[1])*.5;cy=(r[2]+r[3])*.5
                if .025<=width<=.18 and -.82<cx<.48 and -.55<cy<.4 and (not boardrect or not intersects(r,boardrect,.08)):
                    cost=abs(cx+.62)+.5*abs(cy-.0)+.4*abs(width-.075);choices.append((cost,x,z))
            z+=250
    if not choices:raise RuntimeError('Could not find a small clear sailboat position in this view. Frame the wide waterfront like the reference image and try again.')
    _,x,z=min(choices,key=lambda v:v[0]);return x,z

def run(stage,viewport=None):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(ROOT):raise RuntimeError('The sailboat and shoreline ripples are already present.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the present-day Y-up centimetre scene.')
    world=stage.GetPrimAtPath('/World');water=stage.GetPrimAtPath(WATER);shore=stage.GetPrimAtPath(SIDEWALK);wall=stage.GetPrimAtPath(WALL);board=stage.GetPrimAtPath(BOARD);bridge=stage.GetPrimAtPath(BRIDGE)
    if not all([world,water,shore,wall,board,bridge]):raise RuntimeError('The existing water, walkway, wall, bridge or display is missing.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode())!=(0,660):raise RuntimeError('The 2026 scene timeline has changed.')
    parent=stage.GetPrimAtPath('/World/Present_Water')
    if UsdGeom.Xformable(parent).GetOrderedXformOps():raise RuntimeError('The water parent transform differs from the expected setup.')
    worldmatrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(world);wpos=worldmatrix.ExtractTranslation()
    axes=(Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1))
    if abs(wpos[1])>1e-5 or any((worldmatrix.TransformDir(v)-v).GetLength()>1e-6 for v in axes):raise RuntimeError('The world transform is unexpected; no changes made.')
    wat=water.GetAttribute('xformOp:translate');keys=wat.GetTimeSamples() if wat else []
    if not keys or wat.Get(Usd.TimeCode(0)) is None:raise RuntimeError('The existing animated water height is missing.')
    asset=project/'assets'/'Present_Sailboat_2026.usda'
    if not asset.is_file():raise RuntimeError('The present sailboat asset is missing from the assets folder.')
    a=Usd.Stage.Open(str(asset),load=Usd.Stage.LoadAll)
    if not a or not a.GetDefaultPrim() or a.GetDefaultPrim().GetName()!='Sailboat' or abs(UsdGeom.GetStageMetersPerUnit(a)-.01)>1e-8:raise RuntimeError('The sailboat asset is invalid.')
    stage.Load(shore.GetPath());stage.Load(bridge.GetPath())
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);waterbox=cache.ComputeWorldBound(water).ComputeAlignedBox();shorebox=cache.ComputeWorldBound(shore).ComputeAlignedBox();wallbox=cache.ComputeWorldBound(wall).ComputeAlignedBox();bridgebox=cache.ComputeWorldBound(bridge).ComputeAlignedBox()
    if any(b.IsEmpty() for b in (waterbox,shorebox,wallbox,bridgebox)):raise RuntimeError('Could not measure the waterfront geometry.')
    water_y=waterbox.GetMax()[1];offset=water_y-wat.Get(Usd.TimeCode(0))[1];water_facing=wallbox.GetMax()[2]+8
    rocks=[];rockboxes=[]
    for name in ROCKS:
        p=stage.GetPrimAtPath('/World/'+name)
        if not p or not p.IsActive() or UsdGeom.Imageable(p).ComputeVisibility()=='invisible':continue
        stage.Load(p.GetPath());box=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedBox()
        if box.IsEmpty():continue
        rockboxes.append(box);segs=rock_intersections(stage,p,water_y,water_facing)
        if segs:rocks.append((name,segs))
    if not rocks:raise RuntimeError('No visible shoreline rocks intersect the 2026 waterline; no additions made.')
    bx,bz=choose_boat_position(stage,viewport,bridgebox,waterbox,shorebox,board,rockboxes,water_y)
    inverse=worldmatrix.GetInverse();boat_position=inverse.Transform(Gf.Vec3d(bx,water_y,bz));snapshot=layer.ExportToString()
    try:
        root=UsdGeom.Xform.Define(stage,ROOT);UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        foam=UsdShade.Material.Define(stage,ROOT+'/Looks/Soft_Foam');sh=UsdShade.Shader.Define(stage,ROOT+'/Looks/Soft_Foam/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.55,.76,.80));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.8);sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(.38);sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.035,.045,.05));foam.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
        sail=UsdGeom.Xform.Define(stage,ROOT+'/Sailboat');sail.GetPrim().GetReferences().AddReference('./assets/Present_Sailboat_2026.usda');translation=sail.AddTranslateOp();sail.AddRotateYOp().Set(90.);roll=sail.AddRotateXOp(opSuffix='gentleRoll');pitch=sail.AddRotateZOp(opSuffix='gentlePitch');sail.AddScaleOp().Set(Gf.Vec3f(BOAT_SCALE,BOAT_SCALE,BOAT_SCALE))
        def boat_at(t):
            level=wat.Get(Usd.TimeCode(t))[1]+offset;phase=2*math.pi*t/132.0
            return Gf.Vec3d(boat_position[0],level+1.8*math.sin(phase),boat_position[2])
        translation.Set(boat_at(0));roll.Set(0.);pitch.Set(float(.45*math.sin(.65)))
        sample_times=sorted(set(float(t) for t in range(0,661,3))|set(keys))
        for t in sample_times:
            phase=2*math.pi*t/132.;translation.Set(boat_at(t),Usd.TimeCode(t));roll.Set(float(1.0*math.sin(phase)),Usd.TimeCode(t));pitch.Set(float(.45*math.sin(phase+.65)),Usd.TimeCode(t))
        sail.GetPrim().CreateAttribute('userProperties:motion',Sdf.ValueTypeNames.String,custom=True).Set('Follows the existing keyed water level with subtle illustrative bob and roll; not physics buoyancy.')
        ripples=UsdGeom.Xform.Define(stage,ROOT+'/Waterline_Ripples');levelop=ripples.AddTranslateOp();levelop.Set(Gf.Vec3d(0,water_y+2.4,0))
        for t in keys:levelop.Set(Gf.Vec3d(0,wat.Get(Usd.TimeCode(t))[1]+offset+2.4,0),Usd.TimeCode(t))
        def build_ribbons(name,segments,width,phase):
            rng=random.Random(2811+phase);points=[];indices=[]
            for a,b in segments:
                dx=b[0]-a[0];dz=b[2]-a[2];length=math.hypot(dx,dz)
                if length<.25:continue
                half=width*(.7+.6*rng.random())*.5;nx=-dz/length*half;nz=dx/length*half
                p=[inverse.Transform(Gf.Vec3d(a[0]+nx,water_y,a[2]+nz)),inverse.Transform(Gf.Vec3d(b[0]+nx,water_y,b[2]+nz)),inverse.Transform(Gf.Vec3d(b[0]-nx,water_y,b[2]-nz)),inverse.Transform(Gf.Vec3d(a[0]-nx,water_y,a[2]-nz))]
                k=len(points);points.extend(Gf.Vec3f(v[0],0,v[2]) for v in p);indices.extend([k,k+1,k+2,k+3])
            if not points:return
            group=UsdGeom.Xform.Define(stage,ROOT+'/Waterline_Ripples/'+name);drift=group.AddTranslateOp();drift.Set(Gf.Vec3d(2.5*math.sin(phase),0,1.5*math.sin(phase)))
            drift_times=sorted(set(range(0,661,15))|{660})
            for t in drift_times:drift.Set(Gf.Vec3d(2.5*math.sin(2*math.pi*t/132.+phase),0,1.5*math.sin(2*math.pi*t/132.+phase)),Usd.TimeCode(t))
            mesh=UsdGeom.Mesh.Define(stage,str(group.GetPath())+'/Foam');mesh.CreatePointsAttr(points);mesh.CreateFaceVertexCountsAttr([4]*(len(indices)//4));mesh.CreateFaceVertexIndicesAttr(indices);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(foam)
        for i,(name,segments) in enumerate(rocks):
            # Keep broken fragments so the contour reads as foam, not a solid outline.
            sampled=[v for j,v in enumerate(segments) if (j*7+i)%10<6]
            build_ribbons('Rock_%02d'%i,sampled,5.0,i)
        rng=random.Random(2026);streaks=[];left,right=shorebox.GetMin()[0]+80,shorebox.GetMax()[0]-80;pos=left
        while pos<right:
            length=rng.uniform(70,180);z=water_facing+rng.uniform(14,52);n=6
            for j in range(n):
                x1=pos+length*j/n;x2=pos+length*(j+1)/n;z1=z+3*math.sin(j*1.1+pos*.003);z2=z+3*math.sin((j+1)*1.1+pos*.003)
                if x1<right and x2<right:streaks.append((Gf.Vec3d(x1,water_y,z1),Gf.Vec3d(x2,water_y,z2)))
            pos+=length+rng.uniform(170,350)
        build_ribbons('Walkway_Edge',streaks,3.5,7)
        root.GetPrim().CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('A small local sailboat and restrained foam contours follow the existing 2026 water height. Foam follows an approximate initial rock waterline, not a fluid simulation.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot):raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Added a small distant sailboat and restrained ripples around the waterfront rocks and wall.')
    print('Both follow the existing 2026 water height. Play and review before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage(),get_active_viewport())
