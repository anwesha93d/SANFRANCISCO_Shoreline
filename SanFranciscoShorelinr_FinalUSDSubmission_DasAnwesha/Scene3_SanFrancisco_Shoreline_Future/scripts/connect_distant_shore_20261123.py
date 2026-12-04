"""Build a grounded 3D terrain transition between the distant city and hill.

This derives the join from the current stage, so it also works after the optional
earlier skyline preview. It does not move the city, rock, water or waterfront.
"""
import importlib.util, math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

CITY=Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand')
HILL=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
WATER=Sdf.Path('/World/Water')
NEW=Sdf.Path('/Distant_Shore_Rock_Transition_20261123')
MATERIAL=HILL.AppendPath('Materials/material_0')

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('shore_snapshot_helper',str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _along(q,a,b):
    dx=b[0]-a[0];dz=b[2]-a[2];length=dx*dx+dz*dz
    if length<1e-5: return None
    t=((q[0]-a[0])*dx+(q[2]-a[2])*dz)/length
    if t<0 or t>1:return None
    p=Gf.Vec3d(a[0]+t*dx,a[1]+t*(b[1]-a[1]),a[2]+t*dz)
    return t,p,math.hypot(q[0]-p[0],q[2]-p[2])

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront stage first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if stage.GetPrimAtPath(NEW):raise RuntimeError('The distant shoreline connection already exists.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter waterfront stage.')
    land=stage.GetPrimAtPath(CITY);hill=stage.GetPrimAtPath(HILL);water=stage.GetPrimAtPath(WATER)
    material=UsdShade.Material(stage.GetPrimAtPath(MATERIAL))
    if not land or not hill or not water or not material or not hill.IsLoaded():raise RuntimeError('Load the city shoreline, rock and water assets before previewing.')
    cache=UsdGeom.XformCache(0);mesh=UsdGeom.Mesh(land);points=mesh.GetPointsAttr().Get()
    if not points or len(points)<4:raise RuntimeError('City shoreline geometry is missing.')
    outline=[cache.GetLocalToWorldTransform(land).Transform(Gf.Vec3d(p)) for p in points[1:]]
    water_bounds=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    water_y=water_bounds.GetMax()[1]; land_y=sum(p[1] for p in outline)/len(outline)
    candidates={}
    for p in Usd.PrimRange(hill):
        if not p.IsA(UsdGeom.Mesh):continue
        transform=cache.GetLocalToWorldTransform(p)
        for local in UsdGeom.Mesh(p).GetPointsAttr().Get() or []:
            q=transform.Transform(Gf.Vec3d(local))
            if not water_y+25<q[1]<land_y+100:continue
            for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
                hit=_along(q,a,b)
                if not hit:continue
                t,edge,d=hit
                if 50<d<2500:candidates.setdefault(i,[]).append((t,edge,q,d))
    feasible=[]
    for i,entries in candidates.items():
        # Adapt to either the saved scene or the farther skyline preview.
        cutoff=min(e[3] for e in entries)+550
        near=[e for e in entries if e[3]<cutoff]
        if len(near)<30:continue
        lo=min(e[0] for e in near);hi=max(e[0] for e in near)
        a,b=outline[i],outline[(i+1)%len(outline)]
        width=math.hypot(b[0]-a[0],b[2]-a[2])*(hi-lo)
        if width<350:continue
        feasible.append((min(e[3] for e in near),i,near,lo,hi,width))
    if not feasible:raise RuntimeError('Could not find a safe shoreline-to-rock transition; the scene was not changed.')
    _,edge,near,lo,hi,width=min(feasible,key=lambda x:x[0]); n=9
    # Use real hill vertices in ordered bins to ensure the join meets the rock.
    selected=[]
    for j in range(n):
        t=lo+(hi-lo)*j/(n-1)
        close=sorted(near,key=lambda e:(abs(e[0]-t),e[3]))[:max(6,len(near)//100)]
        p=min(close,key=lambda e:e[3]+abs(e[2][1]-land_y)*.3)
        selected.append(p)
    if any(selected[i][0]>=selected[i+1][0] for i in range(n-1)):
        raise RuntimeError('Could not build an ordered shoreline connection safely.')
    # Each strip starts slightly inside the existing land. The far edge is
    # made from actual rock vertices, with small vertical overlap at the join.
    strips=[]
    for t,a,q,d in selected:
        direction=Gf.Vec3d(q[0]-a[0],0,q[2]-a[2]);direction.Normalize()
        start=a-direction*150
        end=Gf.Vec3d(q[0],q[1]-3,q[2])
        middle=(start+end)*.5
        strips.append((start,middle,end))
    flat=[p for row in strips for p in row]
    minimum=[min(p[i] for p in flat) for i in range(3)];maximum=[max(p[i] for p in flat) for i in range(3)]
    minimum[1]=water_y-300
    for path in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models'):
        target=stage.GetPrimAtPath(path)
        if not target:raise RuntimeError('Expected waterfront component is missing: '+path)
        for frame in (0,620,1120,1240):
            bound=UsdGeom.BBoxCache(Usd.TimeCode(frame),['default','render','proxy']).ComputeWorldBound(target).ComputeAlignedRange()
            if not bound.IsEmpty() and all(minimum[i]<=bound.GetMax()[i] and bound.GetMin()[i]<=maximum[i] for i in range(3)):
                raise RuntimeError('The new transition might overlap the bridge or waterfront; no changes made.')
    h=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'helper':h,'snapshot':h._snapshot(stage),'strips':strips,'water_y':water_y,'width':width,'material':material,'selected':selected}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the previous scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(NEW):raise RuntimeError('The scene changed since the shoreline check.')
    try:
        mesh=UsdGeom.Mesh.Define(stage,NEW)
        strips=plan['strips'];n=len(strips);vertices=[p for row in strips for p in row]
        # Extend both long edges below water so the connection remains solid
        # from moving camera angles rather than being a thin floating sheet.
        floor=plan['water_y']-300
        vertices += [Gf.Vec3d(row[0][0],floor,row[0][2]) for row in strips]
        vertices += [Gf.Vec3d(row[2][0],floor,row[2][2]) for row in strips]
        faces=[]
        for i in range(n-1):
            for k in range(2):faces.append((3*i+k,3*i+k+1,3*(i+1)+k+1,3*(i+1)+k))
            faces.append((3*i,3*(i+1),3*n+i+1,3*n+i))
            faces.append((3*i+2,4*n+i,4*n+i+1,3*(i+1)+2))
        faces.extend(((0,3*n,4*n,2),(3*(n-1),3*(n-1)+2,5*n-1,4*n-1)))
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(p) for p in vertices]))
        mesh.CreateFaceVertexCountsAttr([4]*len(faces));mesh.CreateFaceVertexIndicesAttr([i for f in faces for i in f]);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
        st=[]
        for i in range(n):st.extend(((i/(n-1)*3,0),(i/(n-1)*3,.5),(i/(n-1)*3,1)))
        st.extend((i/(n-1)*3,-.5) for i in range(n));st.extend((i/(n-1)*3,1.5) for i in range(n))
        pv=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
        pv.Set(Vt.Vec2fArray([Gf.Vec2f(*v) for v in st]))
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(plan['material'])
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('The waterfront animation unexpectedly changed.')
    except Exception:rollback(stage,plan);raise
    print('Added a %.1f m 3D rock-to-shore transition using the hill material; city, water and waterfront animation unchanged.'%(plan['width']/100))

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before previewing.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
