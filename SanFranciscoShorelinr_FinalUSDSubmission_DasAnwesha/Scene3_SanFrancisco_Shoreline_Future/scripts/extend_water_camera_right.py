"""Extend the existing water toward the active camera's right-hand side.

The original water remains covered. The water's height, rise samples, and
material remain unchanged. Run once in Composer; no scene is saved.
"""
from pxr import Gf, Usd, UsdGeom


def extend_water(stage, camera_right):
    if not stage:
        raise RuntimeError('Open the waterfront scene first; no changes made.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Use the editable root layer; no changes made.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01) > 1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
    water = stage.GetPrimAtPath('/World/Water')
    if not water or not water.IsA(UsdGeom.Mesh):
        raise RuntimeError('Expected water mesh missing; no changes made.')
    ops = UsdGeom.Xformable(water).GetOrderedXformOps()
    if [str(op.GetOpName()) for op in ops] != ['xformOp:translate','xformOp:rotateXYZ','xformOp:scale']:
        raise RuntimeError('Water transform differs from the expected setup; no changes made.')
    tr, rot, scale = [op.GetAttr() for op in ops]
    times = [float(t) for t in range(0,701,100)]
    if tr.GetTimeSamples()!=times or rot.GetTimeSamples() or scale.GetTimeSamples():
        raise RuntimeError('Water animation differs from the expected setup; no changes made.')
    for attr in (tr,rot,scale):
        stack=attr.GetPropertyStack()
        if not stack or stack[0].layer != root:
            raise RuntimeError('A stronger layer controls '+str(attr.GetPath())+'; no changes made.')
    old_default=tr.Get(Usd.TimeCode.Default())
    values=[tr.Get(Usd.TimeCode(t)) for t in times]
    old_scale=scale.Get(Usd.TimeCode.Default())
    rotation=rot.Get(Usd.TimeCode.Default())
    if old_default is None or old_scale is None or rotation is None or any(v is None for v in values):
        raise RuntimeError('Water transforms are unavailable; no changes made.')
    if any(abs(old_scale[i]-v)>1e-5 for i,v in enumerate((120.,.02,100.))) or any(abs(x)>1e-6 for x in rotation):
        raise RuntimeError('Expected the previously expanded water, or this step already ran; no changes made.')
    expected=[0,9.144,18.288,33.528,54.864,79.248,103.632,134.112]
    for v,rise in zip(values,expected):
        if abs(v[1]-values[0][1]-rise)>.001 or abs(v[0]-values[0][0])>1e-5 or abs(v[2]-values[0][2])>1e-5:
            raise RuntimeError('Water level samples differ; no changes made.')
    pts=water.GetAttribute('points').Get(Usd.TimeCode(0))
    if not pts or any(abs(min(p[i] for p in pts)+50)>1e-5 or abs(max(p[i] for p in pts)-50)>1e-5 for i in (0,2)):
        raise RuntimeError('Water geometry dimensions differ; no changes made.')
    parent=water.GetParent()
    matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(parent)
    if any(abs(matrix[i][j]-(1. if i==j else 0.))>1e-6 for i in range(3) for j in range(3)):
        raise RuntimeError('Water parent is rotated or scaled; no changes made.')
    for t in times:
        other=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(parent)
        if any(abs(other[i][j]-matrix[i][j])>1e-6 for i in range(4) for j in range(4)):
            raise RuntimeError('Water parent moves over time; no changes made.')
    direction=Gf.Vec3d(camera_right[0],0,camera_right[2])
    if direction.GetLength()<1e-5:
        raise RuntimeError('Cannot determine horizontal camera right; no changes made.')
    direction.Normalize()
    # Extend the rectangle outward by up to 30 m in the rightward direction.
    # Opposite edges remain fixed, so all previously covered water remains.
    extra_x=3000.*abs(direction[0]); extra_z=3000.*abs(direction[2])
    dx=(extra_x/2.) * (1. if direction[0]>=0 else -1.)
    dz=(extra_z/2.) * (1. if direction[2]>=0 else -1.)
    def shift(v): return type(v)(v[0]+dx,v[1],v[2]+dz)
    def bounds(t):
        cache=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False)
        b=cache.ComputeWorldBound(water).ComputeAlignedRange()
        if b.IsEmpty(): raise RuntimeError('Water bounds unavailable.')
        return Gf.Vec3d(b.GetMin()),Gf.Vec3d(b.GetMax())
    before=[bounds(t) for t in times]
    try:
        # Water primitive is 100 cm wide/deep before its scale operations.
        if not scale.Set(type(old_scale)(old_scale[0]+extra_x/100.,old_scale[1],old_scale[2]+extra_z/100.)):
            raise RuntimeError('Cannot update water width.')
        if not tr.Set(shift(old_default),Usd.TimeCode.Default()): raise RuntimeError('Cannot update water default position.')
        for t,v in zip(times,values):
            if not tr.Set(shift(v),Usd.TimeCode(t)): raise RuntimeError('Cannot update water position at '+str(t))
        for t,v,(lo,hi) in zip(times,values,before):
            newlo,newhi=bounds(t)
            if abs(tr.Get(Usd.TimeCode(t))[1]-v[1])>1e-6 or abs(newlo[1]-lo[1])>1e-5 or abs(newhi[1]-hi[1])>1e-5:
                raise RuntimeError('Water height changed at frame '+str(t))
            if any(newlo[i]>lo[i]+1e-4 or newhi[i]<hi[i]-1e-4 for i in (0,2)):
                raise RuntimeError('Previously covered water was lost at frame '+str(t))
            if abs((newhi[0]-newlo[0])-(hi[0]-lo[0])-extra_x)>1e-3 or abs((newhi[2]-newlo[2])-(hi[2]-lo[2])-extra_z)>1e-3:
                raise RuntimeError('Water coverage did not expand as expected.')
    except Exception:
        scale.Set(old_scale)
        tr.Set(old_default,Usd.TimeCode.Default())
        for t,v in zip(times,values): tr.Set(v,Usd.TimeCode(t))
        print('Water update failed; prior transforms restored.')
        raise
    print('Water extended toward camera right; extra X: %.2f m, extra Z: %.2f m.'%(extra_x/100.,extra_z/100.))
    print('Water heights and existing coverage preserved at all eight keys; no file saved.')
    print('Inspect the right shoreline and view at frames 0 and 700.')


if __name__=='__main__':
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    stage=omni.usd.get_context().get_stage()
    viewport=get_active_viewport()
    if not viewport: raise RuntimeError('Active viewport missing; no changes made.')
    try:
        matrix=Gf.Matrix4d(viewport.view).GetInverse()
        right=matrix.TransformDir(Gf.Vec3d(1,0,0))
    except Exception as e:
        raise RuntimeError('Cannot read the active camera view; no changes made: '+str(e))
    extend_water(stage,right)
