"""Connect the distant illustrative city shore to the existing animated water.

Run once in the open Composer stage. This edits the stage, not the source city,
and does not save. The stage remains visually subject to Composer review.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, Vt

WATER = Sdf.Path('/World/Water')
LAND = Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand')
SLOPE = Sdf.Path('/Illustrative_SF_ShoreGround/SlopingShore')
CITY = Sdf.Path('/SanFrancisco_City_Backdrop')
MARK = 'userProperties:cityShoreWaterConnected20261122'

def _bbox(p,t):
    return UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()

def apply(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up waterfront scene in centimeters.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode() not in (1240,1520) or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('The scene timeline differs from the expected waterfront animation.')
    water=stage.GetPrimAtPath(WATER); land=stage.GetPrimAtPath(LAND)
    slope=stage.GetPrimAtPath(SLOPE); city=stage.GetPrimAtPath(CITY)
    if not all((water,land,slope,city)) or not water.IsA(UsdGeom.Mesh) or not land.IsA(UsdGeom.Mesh) or not slope.IsA(UsdGeom.Mesh):
        raise RuntimeError('Expected water, city land, or old sloped shore is missing.')
    if water.GetAttribute(MARK): raise RuntimeError('The shoreline connection was already applied.')
    mesh=UsdGeom.Mesh(water); points=mesh.GetPointsAttr(); extent=mesh.GetExtentAttr(); st=water.GetAttribute('primvars:st')
    attrs=[points,extent,st]
    for a in attrs:
        stack=a.GetPropertyStack()
        if a.GetTimeSamples() or not stack or stack[0].layer!=root:
            raise RuntimeError('Unexpected animated or overridden water geometry: '+str(a.GetPath()))
    if UsdGeom.PrimvarsAPI(water).GetPrimvar('st').GetInterpolation()!='faceVarying':
        raise RuntimeError('Unexpected water texture-coordinate layout.')
    oldpts=points.Get(); oldext=extent.Get(); oldst=st.Get()
    counts=mesh.GetFaceVertexCountsAttr().Get(); indices=mesh.GetFaceVertexIndicesAttr().Get()
    if len(oldpts)!=8 or len(counts)!=6 or list(counts)!=[4]*6 or len(indices)!=24 or len(oldst)!=24:
        raise RuntimeError('The water mesh layout differs from the expected rectangular surface.')
    if any(abs(abs(p[0])-50)>.001 or abs(abs(p[1])-50)>.001 or abs(abs(p[2])-50)>.001 for p in oldpts):
        raise RuntimeError('The existing water dimensions differ from the expected surface.')
    wm=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(water)
    if abs(wm.GetDeterminant())<1e-8: raise RuntimeError('Water transform is not invertible.')
    # The mesh is an axis-aligned Y-up surface. Never alter its vertical extent.
    for axis in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,0,1)):
        if abs(wm.TransformDir(axis)[1])>1e-5: raise RuntimeError('Water surface is tilted; cannot safely extend.')
    dx=wm.TransformDir(Gf.Vec3d(1,0,0)); dz=wm.TransformDir(Gf.Vec3d(0,0,1))
    if dx[0]<=0 or dz[2]<=0 or abs(dx[2])>1e-5 or abs(dz[0])>1e-5:
        raise RuntimeError('Water axes differ from the expected orientation.')
    landpts=UsdGeom.Mesh(land).GetPointsAttr().Get()
    if not landpts or len(landpts)!=17: raise RuntimeError('City shoreline outline differs from expected.')
    lm=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    edge=[lm.Transform(Gf.Vec3d(p)) for p in landpts[1:]]
    middle=(min(p[0] for p in edge)+max(p[0] for p in edge))*.5
    near=[p for p in edge if p[0]>middle]
    if len(near)<3: raise RuntimeError('Could not determine the city-facing water edge.')
    wb=_bbox(water,0); landbox=_bbox(land,0); slopebox=_bbox(slope,0)
    if wb.IsEmpty() or landbox.IsEmpty() or slopebox.IsEmpty(): raise RuntimeError('Could not measure city or water.')
    if not (landbox.GetMax()[1]>wb.GetMax()[1]+50 and slopebox.GetMax()[1]>landbox.GetMax()[1]+100):
        raise RuntimeError('City or old berm elevation differs from expected.')
    # Extend past the landward edge by 2 meters, so the existing vertical city
    # bank meets water. Keep the city at its original position and elevation.
    newxmin=min(p[0] for p in near)-200.0
    newzmin=min(p[2] for p in near)-200.0
    if not (wb.GetMin()[0]-12000 < newxmin < wb.GetMin()[0]-500 and
            wb.GetMin()[2]-12000 < newzmin < wb.GetMin()[2]-500):
        raise RuntimeError('The gap to the city differs from the expected scene.')
    local=wm.GetInverse().Transform(Gf.Vec3d(newxmin,wb.GetMax()[1],newzmin))
    newpts=Vt.Vec3fArray([Gf.Vec3f(local[0] if p[0]<0 else p[0],p[1],local[2] if p[2]<0 else p[2]) for p in oldpts])
    newext=Vt.Vec3fArray([Gf.Vec3f(local[0],oldext[0][1],local[2]),Gf.Vec3f(oldext[1])])
    # Extrapolate each face's UVs from its existing local planar mapping.
    # This retains the UV coordinates over the original footprint.
    newst=[]; cursor=0
    for count in counts:
        ids=list(indices[cursor:cursor+count]); uv=list(oldst[cursor:cursor+count]); orig=[oldpts[i] for i in ids]
        xavg=sum(p[0] for p in orig)/count; zavg=sum(p[2] for p in orig)/count
        vx=sum((p[0]-xavg)**2 for p in orig); vz=sum((p[2]-zavg)**2 for p in orig)
        for j,i in enumerate(ids):
            vals=[]
            for c in (0,1):
                uavg=sum(q[c] for q in uv)/count
                cx=sum((orig[k][0]-xavg)*(uv[k][c]-uavg) for k in range(count))/vx if vx>1e-10 else 0.
                cz=sum((orig[k][2]-zavg)*(uv[k][c]-uavg) for k in range(count))/vz if vz>1e-10 else 0.
                vals.append(uv[j][c]+cx*(newpts[i][0]-oldpts[i][0])+cz*(newpts[i][2]-oldpts[i][2]))
            newst.append(Gf.Vec2f(*vals))
        cursor+=count
    times=[0,stage.GetEndTimeCode()/2,stage.GetEndTimeCode()]
    water_transform=water.GetAttribute('xformOp:translate')
    samples=water_transform.GetTimeSamples(); motion=[water_transform.Get(Usd.TimeCode(t)) for t in samples]
    city_m=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(city) for t in times]
    before=root.ExportToString()
    try:
        if not points.Set(newpts) or not extent.Set(newext) or not st.Set(Vt.Vec2fArray(newst)): raise RuntimeError('Could not extend water.')
        UsdGeom.Imageable(slope).MakeInvisible()
        if not water.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True): raise RuntimeError('Could not mark shoreline connection.')
        result=_bbox(water,0)
        if result.GetMin()[0]>newxmin+0.1 or result.GetMin()[2]>newzmin+0.1 or abs(result.GetMax()[1]-wb.GetMax()[1])>.001:
            raise RuntimeError('The new surface does not reach the city edge at its original height.')
        if water_transform.GetTimeSamples()!=samples or any(water_transform.Get(Usd.TimeCode(t))!=v for t,v in zip(samples,motion)):
            raise RuntimeError('Water animation changed unexpectedly.')
        if any(UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(city)!=m for t,m in zip(times,city_m)):
            raise RuntimeError('City placement changed unexpectedly.')
        if UsdGeom.Imageable(slope).ComputeVisibility(Usd.TimeCode(0))!=UsdGeom.Tokens.invisible:
            raise RuntimeError('The old elevated berm is still visible.')
    except Exception as error:
        if not root.ImportFromString(before) or root.ExportToString()!=before:
            raise RuntimeError('Could not restore the scene. Do not save.') from error
        raise RuntimeError('No changes kept; original scene restored. '+str(error)) from error
    print('Connected the existing animated water to the city shoreline; city and animation were not moved.')
    print('Old excess berm hidden. Review frames 0 and the high-water frame; this script does not save.')

if __name__=='__main__':
    import omni.usd
    apply(omni.usd.get_context().get_stage())
