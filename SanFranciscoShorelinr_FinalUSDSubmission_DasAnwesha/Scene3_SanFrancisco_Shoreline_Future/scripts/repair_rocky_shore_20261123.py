"""Make the generated city-to-island shore read as a natural rocky bank.

Runs on the open stage only. Edits the previous generated connector and adds
small low rock outcrops; it never moves the city, island or waterfront.
"""
import math
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

SHORE=Sdf.Path('/Distant_Shore_Rock_Transition_20261123')
NEW=Sdf.Path('/Distant_Shore_Natural_Finish_20261123')
WATER=Sdf.Path('/World/Water')
CITY_LAND=Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand')
MARK='userProperties:naturalShoreFinish20261123'
ROWS=25
COLS=9

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('shore_motion_guard',str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing shoreline helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _geometry(old,water):
    # Only reshape the central surface. Its ends and submerged walls continue
    # to meet the established bank and water without creating a floating slab.
    pts=[Gf.Vec3d(p) for p in old]
    for j in range(ROWS):
        u=j/(ROWS-1)
        taper=math.sin(math.pi*u)**2
        for k in range(COLS):
            v=k/(COLS-1)
            inside=math.sin(math.pi*v)**2
            wave=(math.sin(j*1.37+k*.83)+.6*math.sin(j*.52-k*2.03))/1.6
            pts[j*COLS+k][1] += taper*(12+32*inside)*wave
    # Outcrops use modest low asymmetric faceted forms rather than smooth balls.
    groups=[([],[]) for _ in range(3)]
    rock_centers=[]
    def sample(row,col):
        j0=min(ROWS-2,max(0,int(row)));k0=min(COLS-2,max(0,int(col)))
        u=row-j0;v=col-k0
        return (pts[j0*COLS+k0]*(1-v)+pts[j0*COLS+k0+1]*v)*(1-u)+(pts[(j0+1)*COLS+k0]*(1-v)+pts[(j0+1)*COLS+k0+1]*v)*u
    for j in (3,5,7,9,11,13,15,17,19,21):
        for k in (2,4,6):
            # Offset each outcrop independently to avoid a planted grid.
            row=j+.72*math.sin(j*2.41+k*3.9)
            col=k+.55*math.sin(j*4.7-k*1.7)
            center=sample(row,col)
            taper=math.sin(math.pi*j/(ROWS-1))
            seed=math.sin(j*8.77+k*5.61)*.5+.5
            # Keep each outcrop nestled into the bank and low against the island.
            radius=(63+42*seed)*(.7+.3*taper)
            height=(28+31*(1-seed))*(.6+.4*taper)
            x,z=center[0],center[2]; y=center[1]-8
            gi=(j+k)%3;verts,faces=groups[gi];base=len(verts)
            verts.append(Gf.Vec3d(x,y+height*.95,z))
            for n in range(8):
                a=2*math.pi*n/8
                irregular=.72+.28*(.5+.5*math.sin(j*2.8+k*1.3+n*3.1))
                verts.append(Gf.Vec3d(x+math.cos(a)*radius*.46*irregular,y+height*(.76+.15*math.sin(n*2.5+j)),z+math.sin(a)*radius*.36*irregular))
            for n in range(8):
                a=2*math.pi*n/8
                irregular=.72+.28*(.5+.5*math.sin(j*2.8+k*1.3+n*3.1))
                verts.append(Gf.Vec3d(x+math.cos(a)*radius*irregular,y+height*(.12+.10*math.sin(n*3.4+j)),z+math.sin(a)*radius*.72*irregular))
            verts.append(Gf.Vec3d(x,y-25,z))
            for n in range(8):
                a=base+1+n;b=base+1+(n+1)%8
                c=base+9+n;d=base+9+(n+1)%8
                faces.extend(((base,a,b),(a,c,d),(a,d,b),(base+17,d,c)))
            rock_centers.append((Gf.Vec3d(center),radius,height))
    return pts,groups,rock_centers

def _city_bank(stage,water):
    land=stage.GetPrimAtPath(CITY_LAND)
    if not land or not land.IsA(UsdGeom.Mesh):raise RuntimeError('The city shoreline land is missing.')
    source=UsdGeom.Mesh(land).GetPointsAttr().Get()
    if not source or len(source)!=17:raise RuntimeError('The city shoreline outline differs from expected.')
    transform=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    outline=[transform.Transform(Gf.Vec3d(p)) for p in source[1:]]
    center=sum(outline,Gf.Vec3d(0))/len(outline)
    verts=[]
    for i,a in enumerate(outline):
        b=outline[(i+1)%len(outline)]
        d=b-a;d[1]=0
        distance=d.GetLength()
        if distance<1:raise RuntimeError('The city shoreline outline contains a zero-length edge.')
        normal=Gf.Vec3d(d[2],0,-d[0]);normal.Normalize()
        if Gf.Dot(normal,(a+b)*.5-center)<0:normal=-normal
        steps=max(3,int(math.ceil(distance/300.)))
        for j in range(steps):
            t=j/steps; p=a*(1-t)+b*t
            # Taper on both sides of corners to avoid protruding spikes.
            corner=math.sin(math.pi*t)**.5
            n=math.sin(i*2.1+j*1.93)*.5+.5
            mid=normal*(75+100*corner*(.35+.65*n))
            toe=normal*(110+190*corner*(.4+.6*n))
            verts.extend((Gf.Vec3d(p[0]+normal[0]*5,p[1]+2,p[2]+normal[2]*5),
                          Gf.Vec3d(p[0]+mid[0],water+45+40*n,p[2]+mid[2]),
                          Gf.Vec3d(p[0]+toe[0],water-80,p[2]+toe[2])))
    faces=[];n=len(verts)//3
    for i in range(n):
        j=(i+1)%n
        for k in range(2):
            a=i*3+k;b=j*3+k;c=b+1;d=a+1
            faces.extend(((a,b,c),(a,c,d)))
    return verts,faces

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60):raise RuntimeError('Unexpected waterfront animation timeline.')
    if stage.GetPrimAtPath(NEW):raise RuntimeError('The natural shore finish is already present.')
    p=stage.GetPrimAtPath(SHORE);water=stage.GetPrimAtPath(WATER)
    if not p or not p.IsA(UsdGeom.Mesh) or not water:raise RuntimeError('The earlier distant shoreline connector is missing.')
    if not p.GetAttribute('userProperties:organicShore20261123') or p.GetAttribute(MARK):raise RuntimeError('The previous softened shoreline is missing or this finish is already applied.')
    mesh=UsdGeom.Mesh(p);old=mesh.GetPointsAttr().Get()
    if not old or len(old)!=307 or mesh.GetPointsAttr().GetTimeSamples() or UsdGeom.Xformable(p).GetOrderedXformOps():raise RuntimeError('The existing shoreline shape differs from the expected preview.')
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    if bbox.IsEmpty():raise RuntimeError('Cannot measure the water.')
    water_y=bbox.GetMax()[1];pts,groups,centers=_geometry(old,water_y)
    cityverts,cityfaces=_city_bank(stage,water_y)
    allp=pts+[p for vertices,_ in groups for p in vertices]
    lo=[min(p[i] for p in allp) for i in range(3)];hi=[max(p[i] for p in allp) for i in range(3)]
    for path in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models'):
        target=stage.GetPrimAtPath(path)
        if not target:raise RuntimeError('Missing waterfront object: '+path)
        for frame in (0,620,1120,1240):
            b=UsdGeom.BBoxCache(Usd.TimeCode(frame),['default','render','proxy']).ComputeWorldBound(target).ComputeAlignedRange()
            if not b.IsEmpty() and all(lo[i]<=b.GetMax()[i] and b.GetMin()[i]<=hi[i] for i in range(3)):
                raise RuntimeError('The shoreline finish could overlap the bridge or waterfront; no changes made.')
            for i in range(len(cityverts)//3):
                q=cityverts[i*3:i*3+3]+cityverts[((i+1)%(len(cityverts)//3))*3:((i+1)%(len(cityverts)//3))*3+3]
                if not b.IsEmpty() and all(min(p[k] for p in q)<=b.GetMax()[k] and b.GetMin()[k]<=max(p[k] for p in q) for k in range(3)):
                    raise RuntimeError('The city shore could overlap the bridge or waterfront; no changes made.')
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'mesh':mesh,'points':pts,'groups':groups,'centers':centers,'cityverts':cityverts,'cityfaces':cityfaces,'water_y':water_y,'helper':helper,'snapshot':helper._snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the prior scene; do not save.')

def _material(stage,name,color):
    material=UsdShade.Material.Define(stage,NEW.AppendPath('Looks/'+name))
    shader=UsdShade.Shader.Define(stage,NEW.AppendPath('Looks/'+name+'/Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.98)
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(0.)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return material

def apply(stage,plan):
    p=stage.GetPrimAtPath(SHORE)
    if stage!=plan['stage'] or not p or p.GetAttribute(MARK) or stage.GetPrimAtPath(NEW):raise RuntimeError('The shoreline changed after the check.')
    try:
        UsdGeom.Xform.Define(stage,NEW)
        UsdGeom.Scope.Define(stage,NEW.AppendChild('Looks'))
        bank=_material(stage,'Bank',(.16,.155,.13))
        stone=[_material(stage,'Stone%d'%i,c) for i,c in enumerate(((.17,.16,.14),(.21,.20,.17),(.12,.13,.12)))]
        citybank=_material(stage,'CityBank',(.22,.22,.19))
        if not plan['mesh'].GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(p) for p in plan['points']])):raise RuntimeError('Could not reshape shore.')
        if not UsdShade.MaterialBindingAPI.Apply(p).Bind(bank):raise RuntimeError('Could not set the shore material.')
        city=UsdGeom.Mesh.Define(stage,NEW.AppendChild('CityShoreBank'))
        city.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(v) for v in plan['cityverts']]))
        city.CreateFaceVertexCountsAttr(Vt.IntArray([3]*len(plan['cityfaces'])))
        city.CreateFaceVertexIndicesAttr(Vt.IntArray([i for face in plan['cityfaces'] for i in face]))
        city.CreateSubdivisionSchemeAttr('none');city.CreateDoubleSidedAttr(True)
        if not UsdShade.MaterialBindingAPI.Apply(city.GetPrim()).Bind(citybank):raise RuntimeError('Could not bind city shore material.')
        for i,(verts,faces) in enumerate(plan['groups']):
            mesh=UsdGeom.Mesh.Define(stage,NEW.AppendChild('RockOutcrops_%d'%i))
            mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(v) for v in verts]))
            mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3]*len(faces)))
            mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([i for face in faces for i in face]))
            mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
            if not UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(stone[i]):raise RuntimeError('Could not bind rocky material.')
        if not p.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not mark shore finish.')
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('The waterfront animation unexpectedly changed.')
    except Exception:rollback(stage,plan);raise
    print('Added a rough, muted rocky finish to the distant shore. Waterfront and animation unchanged; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();v=get_active_viewport();apply(s,preflight(s,v))
