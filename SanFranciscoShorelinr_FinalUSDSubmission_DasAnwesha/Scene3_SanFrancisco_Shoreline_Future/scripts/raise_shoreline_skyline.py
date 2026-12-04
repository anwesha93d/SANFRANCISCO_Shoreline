"""Raise the illustrative static shoreline and exaggerate skyline height.

The shoreline, land and city move together. A low bank joins the raised land to
its former baseline. Water, bridge and timeline data are not edited.
"""
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt


def raise_skyline(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first; no changes made.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer; no changes made.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01) > 1e-8:
        raise RuntimeError('Expected a Y-up stage measured in centimeters; no changes made.')
    coast_path = Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront')
    bank_path = coast_path.AppendChild('RaisedCoastalBank')
    coast = stage.GetPrimAtPath(coast_path)
    land = stage.GetPrimAtPath(coast_path.AppendChild('CoastalLand'))
    city_path = str(coast_path.AppendChild('CityPlacement'))
    city = stage.GetPrimAtPath(city_path)
    water = stage.GetPrimAtPath('/World/Water')
    bridge = stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    material = UsdShade.Material.Get(stage, coast_path.AppendPath('Looks/Land'))
    if not coast or not land or not land.IsA(UsdGeom.Mesh) or not material or not city or not city.IsLoaded() or not water or not bridge:
        raise RuntimeError('Expected colored shoreline or water not found; no changes made.')
    if UsdGeom.Imageable(city).ComputeVisibility(Usd.TimeCode(0)) == UsdGeom.Tokens.invisible:
        raise RuntimeError('The colored skyline is hidden; no changes made.')
    if city.GetAttribute('userProperties:heightExaggeration') or stage.GetPrimAtPath(bank_path):
        raise RuntimeError('The skyline height adjustment already exists; no changes made.')
    coast_xform = UsdGeom.Xformable(coast)
    if coast_xform.GetOrderedXformOps() or root.GetAttributeAtPath(coast_path.AppendProperty('xformOpOrder')):
        raise RuntimeError('The shoreline already has a transform; no changes made.')
    if root.GetAttributeAtPath(coast_path.AppendProperty('xformOp:translate:coastElevation')):
        raise RuntimeError('The shoreline elevation operation already exists; no changes made.')
    ops = UsdGeom.Xformable(city).GetOrderedXformOps()
    expected = ['xformOp:translate', 'xformOp:rotateX', 'xformOp:scale', 'xformOp:translate:sourceCenter']
    if [str(op.GetOpName()) for op in ops] != expected:
        raise RuntimeError('Skyline transform differs from the expected setup; no changes made.')
    scale = ops[2].GetAttr()
    if any(op.GetAttr().GetTimeSamples() for op in ops):
        raise RuntimeError('Skyline position is animated; no changes made.')
    if abs(float(ops[1].Get()) + 90.0) > 1e-4:
        raise RuntimeError('Skyline orientation differs from the expected setup; no changes made.')
    stack = scale.GetPropertyStack()
    if not stack or stack[0].layer != root:
        raise RuntimeError('A stronger layer controls skyline size; no changes made.')
    before_scale = scale.Get(Usd.TimeCode.Default())
    if before_scale is None or min(before_scale) <= 0 or max(before_scale)-min(before_scale) > .001:
        raise RuntimeError('Skyline is already nonuniformly scaled; no changes made.')
    purposes = [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]
    def bounds(prim, frame):
        result = UsdGeom.BBoxCache(Usd.TimeCode(frame), purposes, useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
        if result.IsEmpty():
            raise RuntimeError('Could not measure ' + str(prim.GetPath()))
        return (Gf.Vec3d(result.GetMin()), Gf.Vec3d(result.GetMax()))
    city_before = bounds(city,0)
    land_before = bounds(land,0)
    water_before = [bounds(water,t) for t in (0,1400,1520)]
    if abs(stage.GetEndTimeCode()-1520.0) > 1e-5:
        raise RuntimeError('Expected the forward-only timeline ending at 1520; no changes made.')
    bridge_before = [UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge) for t in (0,1400,1520)]
    parent_world = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(coast.GetParent())
    if abs(parent_world.GetDeterminant()) < 1e-12:
        raise RuntimeError('The backdrop transform cannot be inverted; no changes made.')
    for frame in (1400,1520):
        now = UsdGeom.XformCache(Usd.TimeCode(frame)).GetLocalToWorldTransform(coast.GetParent())
        if any(abs(now[i][j]-parent_world[i][j])>.000001 for i in range(4) for j in range(4)):
            raise RuntimeError('The backdrop parent moves over time; no changes made.')
    # Keep the shore static, at least 20 cm above the maximum projected water.
    world_raise = max(0.0, water_before[-1][1][1] + 20.0 - land_before[1][1])
    local_raise = parent_world.GetInverse().TransformDir(Gf.Vec3d(0,world_raise,0))
    if abs(local_raise[0])>.001 or abs(local_raise[2])>.001 or local_raise[1] <= 0 or world_raise > 300.0:
        raise RuntimeError('Unexpected shoreline elevation adjustment; no changes made.')
    land_points = UsdGeom.Mesh(land).GetPointsAttr().Get()
    if not land_points or len(land_points) != 17:
        raise RuntimeError('The shoreline geometry differs from expected; no changes made.')
    timeline_before = (stage.GetStartTimeCode(), stage.GetEndTimeCode())
    marker = None
    try:
        # Source city is Z-up; this changes only its source Z (world Y),
        # preserving building bases relative to the raised static land.
        if not scale.Set(type(before_scale)(before_scale[0],before_scale[1],before_scale[2]*2.5)):
            raise RuntimeError('Could not adjust skyline height.')
        move = coast_xform.AddTranslateOp(opSuffix='coastElevation', precision=UsdGeom.XformOp.PrecisionDouble)
        if not move.Set(local_raise):
            raise RuntimeError('Could not raise the shoreline.')
        # Shallow earth faces visually connect the new land to its original
        # height, rather than leaving a raised plane floating in the scene.
        border = [Gf.Vec3f(p) for p in land_points[1:]]
        bottom = [Gf.Vec3f(p[0],p[1]-local_raise[1],p[2]) for p in border]
        points = border + bottom
        n = len(border)
        faces = []
        for i in range(n):
            j=(i+1)%n
            faces.extend([i,j,n+j,n+i])
        bank=UsdGeom.Mesh.Define(stage,bank_path)
        bank.CreatePointsAttr(Vt.Vec3fArray(points))
        bank.CreateFaceVertexCountsAttr(Vt.IntArray([4]*n))
        bank.CreateFaceVertexIndicesAttr(Vt.IntArray(faces))
        bank.CreateSubdivisionSchemeAttr('none')
        bank.CreateDoubleSidedAttr(True)
        UsdShade.MaterialBindingAPI.Apply(bank.GetPrim()).Bind(material)
        after = bounds(city,0)
        land_after = bounds(land,0)
        if abs(land_after[1][1] - (water_before[-1][1][1]+20.0)) > .1:
            raise RuntimeError('The raised shoreline is not at the intended height.')
        if abs((after[0][1]-land_after[1][1]) - (city_before[0][1]-land_before[1][1])) > .1:
            raise RuntimeError('The city base and shoreline no longer align.')
        if abs((after[1][1]-after[0][1]) - 2.5*(city_before[1][1]-city_before[0][1])) > 0.5:
            raise RuntimeError('Skyline height did not change as expected.')
        if any(abs(after[k][j]-city_before[k][j])>.5 for k in (0,1) for j in (0,2)):
            raise RuntimeError('The skyline footprint moved unexpectedly.')
        for i,t in enumerate((0,1400,1520)):
            now=bounds(water,t)
            if any((now[j]-water_before[i][j]).GetLength() > .001 for j in (0,1)):
                raise RuntimeError('Water bounds changed at frame ' + str(t))
            bridge_now=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge)
            if any(abs(bridge_now[r][c]-bridge_before[i][r][c])>.000001 for r in range(4) for c in range(4)):
                raise RuntimeError('The bridge moved at frame ' + str(t))
            if abs(bounds(land,t)[1][1]-land_after[1][1])>.1:
                raise RuntimeError('The shoreline is not static at frame ' + str(t))
        if (stage.GetStartTimeCode(),stage.GetEndTimeCode()) != timeline_before:
            raise RuntimeError('The timeline changed unexpectedly.')
        marker = city.CreateAttribute('userProperties:heightExaggeration', Sdf.ValueTypeNames.Float, custom=True)
        if not marker.Set(2.5):
            raise RuntimeError('Could not record skyline adjustment.')
    except Exception:
        scale.Set(before_scale)
        stage.RemovePrim(bank_path)
        owner = root.GetPrimAtPath(coast_path)
        if owner:
            for name in ('xformOpOrder','xformOp:translate:coastElevation'):
                spec=owner.properties.get(name)
                if spec: owner.RemoveProperty(spec)
        if marker:
            spec = root.GetAttributeAtPath(marker.GetPath())
            owner = root.GetPrimAtPath(city.GetPath())
            if spec and owner: owner.RemoveProperty(spec)
        print('Skyline update stopped; previous size restored.')
        raise
    print('Static shore and city raised %.2f cm so the shore top is 20 cm above the 2100 water.' % world_raise)
    print('Colored skyline heights visually increased 2.5 times; a shallow bank meets the former baseline.')
    print('Water and its animation were not changed. This is an illustrative height exaggeration, not surveyed terrain.')
    print('Check the camera view at frames 0 and 1520; scene not saved.')


if __name__ == '__main__':
    raise_skyline(omni.usd.get_context().get_stage())
