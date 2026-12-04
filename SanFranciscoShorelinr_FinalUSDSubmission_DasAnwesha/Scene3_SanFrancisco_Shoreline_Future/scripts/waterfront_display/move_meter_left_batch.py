"""Move the existing display slightly camera-left as part of a guarded batch.

Import is read-only. The caller must pass the active viewport to preflight.
"""
from pxr import Gf, Sdf, Usd, UsdGeom

PATH = Sdf.Path('/SeaLevelDisplay_Installed')
MARKER = 'userProperties:compositionLeftAdjustment20261122'


def preflight(stage, viewport):
    if not stage or not viewport:
        raise RuntimeError('Open the waterfront scene and its viewport first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('The editable root layer must be selected.')
    if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - 0.01) > 1e-8:
        raise RuntimeError('Expected a Y-up centimeter scene.')
    sign = stage.GetPrimAtPath(PATH)
    body = stage.GetPrimAtPath(PATH.AppendChild('Body'))
    mounts = stage.GetPrimAtPath(PATH.AppendChild('DisplaySupportMounts'))
    if not sign or not body or not body.IsA(UsdGeom.Cube) or not mounts:
        raise RuntimeError('The existing meter, panel or supports are missing.')
    if sign.GetAttribute(MARKER):
        raise RuntimeError('This meter adjustment has already been applied.')
    ops = UsdGeom.Xformable(sign).GetOrderedXformOps()
    if [str(op.GetOpName()) for op in ops] != ['xformOp:translate:displayPlacement', 'xformOp:rotateY:displayPlacement', 'xformOp:scale:displaySize']:
        raise RuntimeError('The meter transform differs from the expected setup.')
    tr = ops[0].GetAttr()
    if any(op.GetAttr().GetTimeSamples() for op in ops[1:]):
        raise RuntimeError('The meter rotation or scale is animated.')
    stack = tr.GetPropertyStack()
    spec = root.GetAttributeAtPath(tr.GetPath())
    if not stack or stack[0].layer != root or not spec or not spec.HasInfo('default'):
        raise RuntimeError('The meter position is not controlled by the root layer.')
    times = list(tr.GetTimeSamples())
    if list(root.ListTimeSamplesForPath(tr.GetPath())) != times:
        raise RuntimeError('The meter has mixed or stronger position keys.')
    default = tr.Get(Usd.TimeCode.Default())
    values = [tr.Get(Usd.TimeCode(t)) for t in times]
    authored = [root.QueryTimeSample(tr.GetPath(),t) for t in times]
    if default is None or any(v is None for v in values + authored):
        raise RuntimeError('Cannot read the meter position.')
    if any((Gf.Vec3d(v)-Gf.Vec3d(default)).GetLength() > 0.001 for v in values):
        raise RuntimeError('The meter is moving rather than fixed; no position change made.')
    try:
        view = Gf.Matrix4d(viewport.view)
        projection = Gf.Matrix4d(viewport.projection)
    except Exception as error:
        raise RuntimeError('The active camera projection is unavailable: ' + str(error))
    if abs(view.GetDeterminant()) < 1e-12:
        raise RuntimeError('The active camera matrix is invalid.')
    camera = view.GetInverse()
    forward = camera.TransformDir(Gf.Vec3d(0, 0, -1))
    right = Gf.Cross(forward, Gf.Vec3d(0, 1, 0))
    if right.GetLength() < 1e-6:
        raise RuntimeError('Cannot determine horizontal screen direction.')
    right.Normalize()
    def project(point):
        q = Gf.Vec4d(point[0], point[1], point[2], 1.0) * view * projection
        if q[3] <= 1e-6:
            raise RuntimeError('The meter is behind the active camera.')
        return (q[0]/q[3], q[1]/q[3])
    half = float(UsdGeom.Cube(body).GetSizeAttr().Get()) / 2.0
    if half <= 0:
        raise RuntimeError('The meter panel size is invalid.')
    world = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(body)
    corners = [world.Transform(Gf.Vec3d(x,y,z)) for x in (-half,half) for y in (-half,half) for z in (-half,half)]
    center = world.Transform(Gf.Vec3d(0,0,0))
    current = project(center)[0]
    derivative = (project(center + right * 100.0)[0] - current) / 100.0
    if derivative <= 1e-9:
        raise RuntimeError('Cannot move the meter left in this view.')
    # 0.11 NDC corresponds to 5.5% of viewport width (~100 px in the supplied view).
    chosen = None
    for fraction in (0.055, 0.04, 0.025, 0.01):
        delta = right * (-2.0*fraction / derivative)
        if delta.GetLength() > 3000:
            continue
        p = [project(c + delta) for c in corners]
        if min(x for x,y in p) >= -0.96 and max(x for x,y in p) <= 0.96 and min(y for x,y in p) >= -0.96 and max(y for x,y in p) <= 0.96:
            chosen = (fraction, delta)
            break
    if chosen is None:
        raise RuntimeError('The meter cannot move left without leaving this view; no changes made.')
    return {'stage': stage, 'root': root, 'sign': sign, 'attr': tr, 'default': default, 'times': times,
            'original': authored, 'values': values, 'fraction': chosen[0], 'delta': chosen[1], 'applied': False}


def _restore(plan):
    attr = plan['attr']
    if not attr.Set(plan['default'], Usd.TimeCode.Default()):
        raise RuntimeError('Could not restore the meter default position.')
    for t,v in zip(plan['times'],plan['original']):
        if not attr.Set(v, Usd.TimeCode(t)):
            raise RuntimeError('Could not restore the meter position at frame ' + str(t))
    marker_path = PATH.AppendProperty(MARKER)
    spec = plan['root'].GetAttributeAtPath(marker_path)
    owner = plan['root'].GetPrimAtPath(PATH)
    if spec and owner:
        owner.RemoveProperty(spec)
    plan['applied'] = False


def apply(stage, plan):
    if plan.get('stage') != stage or plan.get('applied'):
        raise RuntimeError('Invalid or already applied meter plan.')
    delta = plan['delta']
    def shifted(value):
        return type(value)(*(value[i] + delta[i] for i in range(3)))
    try:
        if not plan['attr'].Set(shifted(plan['default']), Usd.TimeCode.Default()):
            raise RuntimeError('Could not move the meter default position.')
        for t,v in zip(plan['times'],plan['values']):
            if not plan['attr'].Set(shifted(v), Usd.TimeCode(t)):
                raise RuntimeError('Could not move the meter at frame ' + str(t))
        marker = plan['sign'].CreateAttribute(MARKER, Sdf.ValueTypeNames.Bool, custom=True)
        if not marker.Set(True):
            raise RuntimeError('Could not record the meter adjustment.')
        if abs(delta[1]) > 1e-8:
            raise RuntimeError('Meter height unexpectedly changed.')
        plan['applied'] = True
    except Exception:
        _restore(plan)
        raise
    print('Meter moved left by approximately %.1f%% of viewport width.' % (100.0*plan['fraction']))


def rollback(stage, plan):
    if plan.get('stage') != stage or not plan.get('applied'):
        raise RuntimeError('No applied meter adjustment to restore.')
    _restore(plan)
