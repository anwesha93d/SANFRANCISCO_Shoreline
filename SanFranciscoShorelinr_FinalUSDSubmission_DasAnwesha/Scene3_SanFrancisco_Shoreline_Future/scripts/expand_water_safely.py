"""Double horizontal water coverage while retaining all sea-level samples.

The near (negative Z) water edge stays fixed. The far side expands toward +Z.
No stage is saved and no material, shoreline, or display is edited.
"""
from pxr import Gf, Usd, UsdGeom


def expand_water(stage):
    if not stage:
        raise RuntimeError('Open the waterfront stage first; no changes made.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Set the editable root layer as the edit target; no changes made.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-0.01) > 1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
    water = stage.GetPrimAtPath('/World/Water')
    if not water or not water.IsA(UsdGeom.Mesh):
        raise RuntimeError('Expected water mesh not found; no changes made.')
    order = [str(op.GetOpName()) for op in UsdGeom.Xformable(water).GetOrderedXformOps()]
    if order != ['xformOp:translate', 'xformOp:rotateXYZ', 'xformOp:scale']:
        raise RuntimeError('Water transform order differs; no changes made.')
    tr = water.GetAttribute('xformOp:translate')
    rot = water.GetAttribute('xformOp:rotateXYZ')
    scale = water.GetAttribute('xformOp:scale')
    times = [float(t) for t in range(0,701,100)]
    if not tr or not rot or not scale or tr.GetTimeSamples() != times or scale.GetTimeSamples() or rot.GetTimeSamples():
        raise RuntimeError('Water samples differ from the expected scene; no changes made.')
    for attr in (tr,scale,rot):
        stack=attr.GetPropertyStack()
        if not stack or stack[0].layer != root:
            raise RuntimeError('A stronger layer controls '+str(attr.GetPath())+'; no changes made.')
    old_scale = scale.Get(Usd.TimeCode.Default())
    old_rotation = rot.Get(Usd.TimeCode.Default())
    old_default = tr.Get(Usd.TimeCode.Default())
    old_values = [tr.Get(Usd.TimeCode(t)) for t in times]
    if old_scale is None or old_rotation is None or old_default is None or any(v is None for v in old_values):
        raise RuntimeError('Cannot read water transforms; no changes made.')
    if any(abs(old_scale[i]-v)>1e-6 for i,v in enumerate((60.0,0.02,50.0))) or any(abs(v)>1e-6 for v in old_rotation):
        raise RuntimeError('Water scale/rotation changed or expansion already applied; no changes made.')
    expected=[0,9.144,18.288,33.528,54.864,79.248,103.632,134.112]
    for value,rise in zip(old_values,expected):
        if abs(value[1]-old_values[0][1]-rise)>0.001 or abs(value[0]-old_values[0][0])>1e-6 or abs(value[2]-old_values[0][2])>1e-6:
            raise RuntimeError('Water animation values differ; no changes made.')
    points=water.GetAttribute('points').Get(Usd.TimeCode(0))
    if not points or abs(min(p[2] for p in points)+50)>1e-5 or abs(max(p[2] for p in points)-50)>1e-5:
        raise RuntimeError('Water geometry dimensions differ; no changes made.')
    parent=water.GetParent()
    parent_matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(parent)
    if any(abs(parent_matrix[i][j]-(1.0 if i==j else 0.0))>1e-6 for i in range(3) for j in range(3)):
        raise RuntimeError('Water parent is rotated or scaled; no changes made.')
    for t in times:
        current=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(parent)
        if any(abs(current[i][j]-parent_matrix[i][j])>1e-6 for i in range(4) for j in range(4)):
            raise RuntimeError('Water parent moves over time; no changes made.')
    def bounds(t):
        b=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False).ComputeWorldBound(water).ComputeAlignedRange()
        if b.IsEmpty(): raise RuntimeError('Water bounds unavailable.')
        return (Gf.Vec3d(b.GetMin()),Gf.Vec3d(b.GetMax()))
    before=[bounds(t) for t in times]
    # Cube local near edge z=-50. Double depth, shifting by 50*old Z scale.
    z_offset=50.0*old_scale[2]
    def shifted(v):
        return type(v)(v[0],v[1],v[2]+z_offset)
    try:
        if not scale.Set(type(old_scale)(old_scale[0]*2,old_scale[1],old_scale[2]*2)):
            raise RuntimeError('Could not change water scale.')
        if not tr.Set(shifted(old_default),Usd.TimeCode.Default()):
            raise RuntimeError('Could not update default water position.')
        for t,value in zip(times,old_values):
            if not tr.Set(shifted(value),Usd.TimeCode(t)):
                raise RuntimeError('Could not update water frame '+str(t))
        for t,value,(old_min,old_max) in zip(times,old_values,before):
            new_min,new_max=bounds(t)
            if abs(tr.Get(Usd.TimeCode(t))[1]-value[1])>1e-6 or abs(new_min[1]-old_min[1])>1e-5 or abs(new_max[1]-old_max[1])>1e-5:
                raise RuntimeError('Water height changed at frame '+str(t))
            if abs(new_min[2]-old_min[2])>1e-5 or abs((new_max[2]-new_min[2])-2*(old_max[2]-old_min[2]))>1e-5:
                raise RuntimeError('Water near edge/depth failed verification at frame '+str(t))
            if abs((new_max[0]-new_min[0])-2*(old_max[0]-old_min[0]))>1e-5:
                raise RuntimeError('Water width failed verification at frame '+str(t))
    except Exception:
        scale.Set(old_scale)
        tr.Set(old_default,Usd.TimeCode.Default())
        for t,value in zip(times,old_values): tr.Set(value,Usd.TimeCode(t))
        print('Water update failed; original transforms restored.')
        raise
    print('Water coverage doubled: 120 m wide x 100 m long, with shoreward edge unchanged.')
    print('All eight water heights preserved; no wave material, platform, shoreline, or display edits.')
    print('Review shoreline and water appearance in the viewport; no save performed.')


if __name__=='__main__':
    import omni.usd
    expand_water(omni.usd.get_context().get_stage())
