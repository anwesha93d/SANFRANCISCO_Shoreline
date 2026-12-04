"""Replace the flat distant shore connector with a textured, tapered bank.

This preview expects the earlier rock-to-shore connector to be present. It
modifies only that generated mesh and does not save the scene.
"""
import math
import importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, Vt

PATH=Sdf.Path('/Distant_Shore_Rock_Transition_20261123')
WATER=Sdf.Path('/World/Water')
MARK='userProperties:organicShore20261123'
ROWS=25
COLS=9

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('shore_motion_snapshot',str(path))
    if not spec or not spec.loader:raise RuntimeError('Missing shoreline safety helper.')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def _smooth(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)

def _source(rows,u,v):
    r=u*8.;i=min(7,int(r));a=r-i
    c=v*2.;k=min(1,int(c));b=c-k
    p=(rows[i][k]*(1-b)+rows[i][k+1]*b)
    q=(rows[i+1][k]*(1-b)+rows[i+1][k+1]*b)
    return p*(1-a)+q*a

def _make_mesh(old,water):
    rows=[[Gf.Vec3d(old[3*i+k]) for k in range(3)] for i in range(9)]
    verts=[];uv=[]
    for j in range(ROWS):
        u=j/(ROWS-1)
        edge=_smooth(min(u,1-u)/.17)
        for k in range(COLS):
            v=k/(COLS-1);p=_source(rows,u,v)
            # Taper the two exposed ends under the water, and introduce a
            # restrained irregular profile through the middle of the bank.
            texture=(math.sin(17*u+9*v)+.45*math.sin(33*u-15*v)+.25*math.cos(57*u+19*v))/1.7
            interior=math.sin(math.pi*v)
            y=water-35.+edge*(p[1]-(water-35.)+28.*interior*texture)
            p[1]=y
            verts.append(p)
            # The original hill's material explicitly reads st0, not st.
            uv.append(Gf.Vec2f(p[0]/300.,p[2]/300.))
    floor=water-300.
    # Side walls extend below the entire water animation, eliminating a paper edge.
    for side in (0,COLS-1):
        for j in range(ROWS):
            p=verts[j*COLS+side];verts.append(Gf.Vec3d(p[0],floor,p[2]));uv.append(Gf.Vec2f(p[0]/300.,p[2]/300.))
    faces=[]
    for j in range(ROWS-1):
        for k in range(COLS-1):
            a=j*COLS+k;b=a+1;c=(j+1)*COLS+k+1;d=c-1
            faces.extend(((a,b,c),(a,c,d)))
        for side,base in ((0,ROWS*COLS),(COLS-1,ROWS*COLS+ROWS)):
            a=j*COLS+side;b=(j+1)*COLS+side;c=base+j+1;d=base+j
            faces.extend(((a,b,c),(a,c,d)))
    # Close each tapered end down to the underwater bottom.
    for row in (0,ROWS-1):
        for k in range(COLS-1):
            a=row*COLS+k;b=a+1
            # End walls share a linearly interpolated submerged lower edge.
            start=verts[ROWS*COLS+row];end=verts[ROWS*COLS+ROWS+row]
            for index in (k,k+1):
                t=index/(COLS-1);p=start*(1-t)+end*t
                verts.append(p);uv.append(Gf.Vec2f(p[0]/300.,p[2]/300.))
            d=len(verts)-2;c=len(verts)-1
            faces.extend(((a,b,c),(a,c,d)))
    return verts,uv,faces

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront stage first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    p=stage.GetPrimAtPath(PATH);water=stage.GetPrimAtPath(WATER)
    if not p or not p.IsA(UsdGeom.Mesh) or not water:raise RuntimeError('The previous distant shore connection is missing; apply the previous preview first.')
    if p.GetAttribute(MARK):raise RuntimeError('The softened shoreline preview is already applied.')
    mesh=UsdGeom.Mesh(p);old=mesh.GetPointsAttr().Get()
    if not old or len(old)!=45 or mesh.GetPointsAttr().GetTimeSamples():raise RuntimeError('The existing shoreline geometry differs from expected.')
    if UsdGeom.Xformable(p).GetOrderedXformOps():raise RuntimeError('The existing shoreline has an unexpected transform.')
    original_st=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st')
    if not original_st or len(original_st.Get() or [])!=45:raise RuntimeError('The original shoreline texture coordinates are missing.')
    tex=stage.GetPrimAtPath('/World/FREE_Sandy_Rock_Hill/Materials/material_0/uvset0')
    if not tex or not tex.GetAttribute('inputs:varname') or tex.GetAttribute('inputs:varname').Get()!='st0':raise RuntimeError('The rock texture mapping has changed.')
    bounds=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    if bounds.IsEmpty():raise RuntimeError('Cannot measure the water.')
    water_y=bounds.GetMax()[1];verts,uv,faces=_make_mesh(old,water_y)
    lo=[min(x[i] for x in verts) for i in range(3)];hi=[max(x[i] for x in verts) for i in range(3)]
    for path in ('/World/Golden_Gate_Bridge_Connected','/World/Waterfront_Reference_Models'):
        target=stage.GetPrimAtPath(path)
        if not target:raise RuntimeError('Missing waterfront geometry: '+path)
        for frame in (0,620,1120,1240):
            b=UsdGeom.BBoxCache(Usd.TimeCode(frame),['default','render','proxy']).ComputeWorldBound(target).ComputeAlignedRange()
            if not b.IsEmpty() and all(lo[i]<=b.GetMax()[i] and b.GetMin()[i]<=hi[i] for i in range(3)):
                raise RuntimeError('The softened shore might overlap the bridge or waterfront; no changes made.')
    h=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'mesh':mesh,'vertices':verts,'uv':uv,'faces':faces,'snapshot':h._snapshot(stage),'helper':h,'water_y':water_y}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the previous scene; do not save.')

def apply(stage,plan):
    p=stage.GetPrimAtPath(PATH)
    if stage!=plan['stage'] or not p or p.GetAttribute(MARK):raise RuntimeError('The shoreline changed after the safety check.')
    try:
        m=plan['mesh'];faces=plan['faces']
        if not m.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(x) for x in plan['vertices']])):raise RuntimeError('Could not update shoreline points.')
        if not m.GetFaceVertexCountsAttr().Set(Vt.IntArray([3]*len(faces))):raise RuntimeError('Could not update shoreline faces.')
        if not m.GetFaceVertexIndicesAttr().Set(Vt.IntArray([i for f in faces for i in f])):raise RuntimeError('Could not update shoreline topology.')
        pv=UsdGeom.PrimvarsAPI(m).CreatePrimvar('st0',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
        if not pv.Set(Vt.Vec2fArray(plan['uv'])):raise RuntimeError('Could not map the rock texture.')
        # Remove stale st values: topology now has a different vertex count.
        UsdGeom.PrimvarsAPI(m).RemovePrimvar('st')
        if not p.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Could not mark the preview.')
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('Waterfront animation unexpectedly changed.')
    except Exception:rollback(stage,plan);raise
    print('Softened the distant shore with tapered geometry and corrected rock texture coordinates. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
