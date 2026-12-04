"""Install a precomputed PhysX moored boat into the open waterfront stage.

The rigid hull response, sampled buoyancy, current and tension-only tether
were computed in PhysX at 60 Hz. Waves are an analytical approximation, not
fluid simulation or a measurement of the visual water shader. No stage save.
"""
import hashlib, importlib.util, json, math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

FOLDER=Path(__file__).resolve().parent
TRACE=FOLDER/'moored_boat_physx_trace_20261123.json'
HASH='2e65797c1910dafe52ec58d488254f33302ccdb439b8e9b9f29bf558dc71e38e'
BOAT=Sdf.Path('/Moored_Boat_PhysX_Baked_20261123')
WATER=Sdf.Path('/World/Water')
TIMES=(0,160,320,480,640,800,960,1120,1240)
RISES=(0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112)
BLOCKERS=('/SeaLevelDisplay_Installed/Body','/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models/MOVING_overlook_deck','/World/Waterfront_Reference_Models/SEPARATE_connection_deck','/World/Waterfront_Reference_Models/FIXED_curved_promenade','/SeaLevelBuoy_PhysX_Baked','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill')

def _helper():
    path=FOLDER/'move_background_for_depth.py';s=importlib.util.spec_from_file_location('moored_boat_guard',str(path))
    if not s or not s.loader:raise RuntimeError('Missing scene safety helper: '+str(path))
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def _box(stage,path,t):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Expected scene component missing: '+str(path))
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
    return b

def _rect(view,projection,points):
    out=[]
    for p in points:
        q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
        if q[3]<=1e-6:return None
        out.append((q[0]/q[3],q[1]/q[3]))
    return min(q[0] for q in out),max(q[0] for q in out),min(q[1] for q in out),max(q[1] for q in out)

def _corners(lo,hi):return [Gf.Vec3d(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
def _overlap(a,b):return a[0]<b[1] and a[1]>b[0] and a[2]<b[3] and a[3]>b[2]

def _read():
    if not TRACE.is_file():raise RuntimeError('The tested PhysX boat trajectory file is missing.')
    raw=TRACE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH:raise RuntimeError('The verified boat simulation data has changed.')
    data=json.loads(raw);samples=data.get('samples_cm_quat_wxyz',[])
    if data.get('fps')!=60 or data.get('water_keys_cm')!=[[t,r] for t,r in zip(TIMES,RISES)] or len(samples)!=1241:raise RuntimeError('The boat simulation data differs from the water animation.')
    if any(len(row)!=7 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in row) for row in samples):raise RuntimeError('Invalid boat positions.')
    return data,samples

def preflight(stage,viewport):
    if not stage or not viewport:raise RuntimeError('Open the waterfront scene and camera first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if stage.GetPrimAtPath(BOAT):raise RuntimeError('The moored boat is already installed.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter 0–1240 waterfront timeline.')
    data,rows=_read();water=stage.GetPrimAtPath(WATER);attr=water.GetAttribute('xformOp:translate') if water else None
    if not attr or attr.GetTimeSamples()!=list(map(float,TIMES)):raise RuntimeError('Water animation differs from the simulation.')
    a=attr.Get(0)
    if any(abs(attr.Get(t)[1]-a[1]-r)>.002 or abs(attr.Get(t)[0]-a[0])>.002 or abs(attr.Get(t)[2]-a[2])>.002 for t,r in zip(TIMES,RISES)):raise RuntimeError('Water animation differs from the simulation.')
    wb=_box(stage,WATER,0);water_y=wb.GetMax()[1];lo,hi=wb.GetMin(),wb.GetMax()
    view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12 or abs(proj.GetDeterminant())<1e-12:raise RuntimeError('The viewport camera is invalid.')
    boxes=[]
    for frame in (0,620,1120,1240):
        scene=[_box(stage,p,frame) for p in BLOCKERS]
        # Screen-space only for small foreground structures. A distant bridge
        # spans the horizon and is handled by physical clearance instead.
        projected=[_rect(view,proj,_corners(b.GetMin(),b.GetMax())) for b in scene[:1]+scene[2:6]]
        boxes.append((scene,[r for r in projected if r]))
    xmin=min(r[0] for r in rows)-170.;xmax=max(r[0] for r in rows)+170.
    zmin=min(r[2] for r in rows)-170.;zmax=max(r[2] for r in rows)+170.
    candidates=[]
    for ix in range(1,64):
        x=float(lo[0]+(hi[0]-lo[0])*ix/64.)
        for iz in range(1,64):
            z=float(lo[2]+(hi[2]-lo[2])*iz/64.)
            if x+xmin<lo[0]+50 or x+xmax>hi[0]-50 or z+zmin<lo[2]+50 or z+zmax>hi[2]-50:continue
            rects=[];valid=True
            for idx,frame in enumerate((0,620,1120,1240)):
                row=rows[frame]; yy=water_y+row[1]
                points=_corners(Gf.Vec3d(x+row[0]-170,yy-35,z+row[2]-170),Gf.Vec3d(x+row[0]+170,yy+90,z+row[2]+170))
                rect=_rect(view,proj,points)
                if rect is None or rect[0]<-.94 or rect[1]>.94 or rect[2]<-.94 or rect[3]>.94 or rect[1]-rect[0]<.015 or rect[1]-rect[0]>.24:valid=False;break
                if any(_overlap(rect,r) for r in boxes[idx][1]):valid=False;break
                for b in boxes[idx][0]:
                    a,bmax=b.GetMin(),b.GetMax()
                    if x+xmax>=a[0]-30 and x+xmin<=bmax[0]+30 and z+zmax>=a[2]-30 and z+zmin<=bmax[2]+30:valid=False;break
                if not valid:break
                rects.append(rect)
            if valid:
                cx=(rects[0][0]+rects[0][1])*.5;cy=(rects[0][2]+rects[0][3])*.5
                candidates.append(((cx-.3)**2+(cy+.54)**2,x,z,rects))
    if not candidates:raise RuntimeError('No clear water position is visible for the boat. Reframe the camera to include open water and try again.')
    _,x,z,rects=min(candidates,key=lambda c:c[0]);helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'helper':helper,'snapshot':helper._snapshot(stage),'data':data,'rows':rows,'x':x,'z':z,'water_y':water_y,'rects':rects}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore prior scene; do not save.')

def _rope_points(anchor,end,length):
    # Fixed-anchor, tension-only line. A slack line bows down until its
    # sampled polyline reaches its unstretched length; taut line is straight.
    def curve(sag):
        return [anchor*(1-i/12.)+end*(i/12.)+Gf.Vec3d(0,-sag*4*(i/12.)*(1-i/12.),0) for i in range(13)]
    def arclen(v):return sum((b-a).GetLength() for a,b in zip(v,v[1:]))
    if (end-anchor).GetLength()>=length:return curve(0.)
    lo,hi=0.,length
    for _ in range(22):
        mid=(lo+hi)*.5
        if arclen(curve(mid))<length:lo=mid
        else:hi=mid
    return curve((lo+hi)*.5)

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(BOAT):raise RuntimeError('Scene changed since the boat check.')
    try:
        parent=UsdGeom.Xform.Define(stage,BOAT);p=parent.GetPrim()
        p.SetCustomDataByKey('simulation','Baked CPU PhysX rigid body, four hydrostatic sampling forces, analytical waves, current, drag and tension-only spring-damper mooring. Not a fluid simulation or wave-shader coupling.')
        p.SetCustomDataByKey('simulationSHA256',HASH)
        hull=UsdGeom.Xform.Define(stage,BOAT.AppendChild('Boat'))
        translation=hull.AddTranslateOp();orientation=hull.AddOrientOp()
        site=Gf.Vec3d(plan['x'],plan['water_y'],plan['z']);anchor=site+Gf.Vec3d(*plan['data']['anchor_cm']);length=float(plan['data']['rope_length_cm'])
        looks=UsdGeom.Scope.Define(stage,BOAT.AppendChild('Looks'))
        def mat(name,color):
            m=UsdShade.Material.Define(stage,looks.GetPath().AppendChild(name));s=UsdShade.Shader.Define(stage,m.GetPath().AppendChild('Surface'));s.CreateIdAttr('UsdPreviewSurface');s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.65);m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m
        navy=mat('HullPaint',(.045,.12,.19));cream=mat('Deck',(.72,.70,.61));ropeMat=mat('MooringLine',(.42,.29,.16))
        mesh=UsdGeom.Mesh.Define(stage,hull.GetPath().AppendChild('Hull'))
        points=[(-150,22,-48),(-150,22,48),(95,22,60),(150,22,0),(95,22,-60),(-112,-22,-30),(-112,-22,30),(74,-22,38),(118,-22,0),(74,-22,-38)]
        faces=[(0,1,6,5),(1,2,7,6),(2,3,8,7),(3,4,9,8),(4,0,5,9),(5,6,7,8,9),(0,4,3,2,1)]
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for v in points]));mesh.CreateFaceVertexCountsAttr([len(f) for f in faces]);mesh.CreateFaceVertexIndicesAttr([v for f in faces for v in f]);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(navy)
        for name,center,size in [('Seat_A',(-60,25,0),(30,5,76)),('Seat_B',(45,25,0),(30,5,76)),('Rim_Left',(-10,24,-49),(220,5,7)),('Rim_Right',(-10,24,49),(220,5,7))]:
            c=UsdGeom.Cube.Define(stage,hull.GetPath().AppendChild(name));c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*center));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(cream)
        rope=UsdGeom.BasisCurves.Define(stage,BOAT.AppendChild('MooringRope'));rope.CreateTypeAttr('linear');rope.CreateCurveVertexCountsAttr([13]);rope.CreateWidthsAttr([3.]);rope.SetWidthsInterpolation('constant');UsdShade.MaterialBindingAPI.Apply(rope.GetPrim()).Bind(ropeMat)
        for t,row in enumerate(plan['rows']):
            pos=site+Gf.Vec3d(*row[:3]);q=Gf.Quatd(row[3],Gf.Vec3d(*row[4:]));end=pos+Gf.Rotation(q).TransformDir(Gf.Vec3d(-125,0,0))
            if not translation.Set(pos,Usd.TimeCode(t)) or not orientation.Set(Gf.Quatf(float(q.GetReal()),Gf.Vec3f(q.GetImaginary())),Usd.TimeCode(t)):raise RuntimeError('Could not write boat trajectory.')
            if not rope.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(v) for v in _rope_points(anchor,end,length)]),Usd.TimeCode(t)):raise RuntimeError('Could not write mooring rope.')
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('Existing waterfront animation unexpectedly changed.')
    except Exception:rollback(stage,plan);raise
    print('Installed a moored boat with PhysX-computed buoyancy and tether, baked for replay. Analytical waves are illustrative; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();v=get_active_viewport();apply(s,preflight(s,v))
