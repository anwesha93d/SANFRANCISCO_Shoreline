"""Slow the present-day sailboat and add a restrained moving wake.

Run in the open Present scene with playback paused. The wake is an artistic
animation tied to the boat path and water level, not a fluid simulation.
The scene remains unsaved for review.
"""
from pathlib import Path
import bisect,math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

LIFE='/World/Present_Shore_Life_2026'
BOAT=LIFE+'/Sailboat'
WATER='/World/Present_Water/Water_Surface'
WAKE=LIFE+'/Moderate_Sailboat_Wake_20261130'
MARK='presentBoatModerateSpeed20261130'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_present.usd':
        raise RuntimeError('Open the Present scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable Present root layer first.')
    boat=stage.GetPrimAtPath(BOAT);water=stage.GetPrimAtPath(WATER);parent=stage.GetPrimAtPath(LIFE)
    if not boat or not water or not parent:raise RuntimeError('The existing boat or water was not found.')
    if stage.GetPrimAtPath(WAKE) or boat.GetCustomDataByKey(MARK):
        print('The moderate boat and wake adjustment is already present.');return
    move=boat.GetAttribute('xformOp:translate');yaw=boat.GetAttribute('xformOp:rotateY')
    wt=water.GetAttribute('xformOp:translate')
    if not move or not yaw or not wt or any(a.GetConnections() for a in (move,yaw,wt)):
        raise RuntimeError('The expected boat or water controls are not available.')
    keys=move.GetTimeSamples();ykeys=yaw.GetTimeSamples()
    if len(keys)<20 or keys[0]!=0 or abs(keys[-1]-660)>1e-5 or ykeys!=keys:
        raise RuntimeError('The existing sailboat course differs from the expected route.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()<660:
        raise RuntimeError('The existing scene timeline is not the expected range.')
    positions=[move.Get(Usd.TimeCode(t)) for t in keys]
    headings=[float(yaw.Get(Usd.TimeCode(t))) for t in keys]
    if any(p is None for p in positions):raise RuntimeError('Boat position samples are incomplete.')
    olddefaults=(move.Get(),yaw.Get())
    def interp(values,t):
        t=max(keys[0],min(keys[-1],float(t)))
        i=bisect.bisect_right(keys,t)-1
        if i>=len(keys)-1:return values[-1]
        f=(t-keys[i])/(keys[i+1]-keys[i])
        return values[i]*(1-f)+values[i+1]*f
    def path(t):return interp(positions,t%660.)
    def direction(t):
        p0=path(t-1.);p1=path(t+1.)
        dx,dz=p1[0]-p0[0],p1[2]-p0[2];length=math.hypot(dx,dz)
        if length<1e-5:raise RuntimeError('The boat path has an unexpected stationary section.')
        return dx/length,dz/length
    xf=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(parent)
    if any((xf.TransformDir(v)-v).GetLength()>1e-5 for v in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1))):
        raise RuntimeError('The boat parent transform is not axis-aligned.')
    bounds=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    water0=wt.Get(Usd.TimeCode(0))
    if bounds.IsEmpty() or water0 is None:raise RuntimeError('Cannot determine the water surface.')
    water_local0=float(bounds.GetMax()[1]-xf.ExtractTranslation()[1])
    if abs(positions[0][1]-water_local0)>100:raise RuntimeError('The boat is unexpectedly far from the water.')
    def water_y(t):
        w=wt.Get(Usd.TimeCode(t))
        if w is None:raise RuntimeError('Water height animation is incomplete.')
        return water_local0+float(w[1]-water0[1])+2.0
    newmove=[];newyaw=[]
    for t in keys:
        old=interp(positions,t);slow=interp(positions,t*.5)
        newmove.append(type(old)(slow[0],old[1],slow[2]))
        newyaw.append(interp(headings,t*.5))
    # Seven short, tapering pairs of water-surface streaks; each one follows
    # the route travelled by the boat, with a modest stern offset.
    allwake=[]
    for row in range(7):
        frames=[]
        for t in range(0,661,12):
            u=(t-(row+1)*20)*.5
            p=path(u);dx,dz=direction(u);nx,nz=-dz,dx
            y=water_y(t);spread=58.+row*16.;length=45.+row*9.;width=max(1.5,5.-row*.5)
            verts=[]
            for side in (-1.,1.):
                cx=p[0]-dx*215.+nx*side*spread;cz=p[2]-dz*215.+nz*side*spread
                # Slant outward slightly to suggest a soft V rather than a ring.
                lx,lz=nx*side*.90-dx*.44,nz*side*.90-dz*.44
                rx,rz=-lz,lx
                for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    verts.append(Gf.Vec3f(cx+lx*length*.5*a+rx*width*.5*b,y,cz+lz*length*.5*a+rz*width*.5*b))
            frames.append((t,Vt.Vec3fArray(verts)))
        allwake.append(frames)
    try:
        for a in (move,yaw):
            for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
        for t,p,h in zip(keys,newmove,newyaw):
            move.Set(p,Usd.TimeCode(t));yaw.Set(float(h),Usd.TimeCode(t))
        move.Set(newmove[0]);yaw.Set(float(newyaw[0]))
        UsdGeom.Xform.Define(stage,WAKE);UsdGeom.Scope.Define(stage,WAKE+'/Looks')
        for row,frames in enumerate(allwake):
            mat=UsdShade.Material.Define(stage,WAKE+'/Looks/Ripple_%02d'%row)
            sh=UsdShade.Shader.Define(stage,str(mat.GetPath())+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
            sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.42,.57,.61))
            sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.70)
            sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(.20*(1-row/8.))
            sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.012,.018,.02))
            mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
            mesh=UsdGeom.Mesh.Define(stage,WAKE+'/Ripple_%02d'%row)
            mesh.CreateSubdivisionSchemeAttr().Set('none');mesh.CreateDoubleSidedAttr().Set(True)
            mesh.CreateFaceVertexCountsAttr().Set(Vt.IntArray([4,4]))
            mesh.CreateFaceVertexIndicesAttr().Set(Vt.IntArray([0,1,2,3,4,5,6,7]))
            pts=mesh.GetPointsAttr();pts.Set(frames[0][1])
            for t,value in frames:pts.Set(value,Usd.TimeCode(t))
            UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
        boat.SetCustomDataByKey(MARK,.5)
        print('Boat horizontal travel and turning set to 50% speed; water-height bob and passengers preserved.')
        print('Added seven subtle animated wake pairs following the boat and water level. Scene not saved.')
    except Exception:
        # Restore only the fields this script touched, preserving other work.
        for a,vals in ((move,positions),(yaw,headings)):
            for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
            for t,v in zip(keys,vals):a.Set(v,Usd.TimeCode(t))
        move.Set(olddefaults[0]);yaw.Set(olddefaults[1])
        boat.ClearCustomDataByKey(MARK)
        root=stage.GetPrimAtPath(WAKE)
        if root:UsdGeom.Imageable(root).MakeInvisible()
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
