"""Place the existing fixed sea-level meter toward the left of this view.

Run with the intended Composer camera active. Position is recomputed from the
camera on every run, not shifted by a fixed amount. This changes only the
meter's existing translation values and does not save the stage.
"""
import omni.usd
from omni.kit.viewport.utility import get_active_viewport
from pxr import Gf, Usd, UsdGeom

stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront stage first; no changes made.')
root = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
    raise RuntimeError('Select the editable root layer; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage) - .01) > 1e-8:
    raise RuntimeError('Expected a Y-up, centimeter stage; no changes made.')
sign = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
body = stage.GetPrimAtPath('/SeaLevelDisplay_Installed/Body')
mounts = stage.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts')
deck = stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
if not sign or not body or not mounts or not deck or not body.IsA(UsdGeom.Cube):
    raise RuntimeError('The expected meter, its supports or the overlook is missing; no changes made.')
ops = UsdGeom.Xformable(sign).GetOrderedXformOps()
expected = ['xformOp:translate:displayPlacement','xformOp:rotateY:displayPlacement','xformOp:scale:displaySize']
if [str(op.GetOpName()) for op in ops] != expected:
    raise RuntimeError('The meter transform has changed; no changes made.')
translate = ops[0].GetAttr()
times = [float(t) for t in range(0,701,100)]
stack = translate.GetPropertyStack()
if translate.GetTimeSamples() != times or not stack or stack[0].layer != root:
    raise RuntimeError('The meter position keys or edit layer differ; no changes made.')
if any(op.GetAttr().GetTimeSamples() for op in ops[1:]):
    raise RuntimeError('Meter rotation or scale is animated; no changes made.')
default = translate.Get(Usd.TimeCode.Default())
values = [translate.Get(Usd.TimeCode(t)) for t in times]
if default is None or any(v is None for v in values):
    raise RuntimeError('Could not read meter positions; no changes made.')
if any((Gf.Vec3d(v)-Gf.Vec3d(values[0])).GetLength() > 0.001 for v in values[1:]):
    raise RuntimeError('The meter no longer has a fixed position; no changes made.')

vp = get_active_viewport()
if not vp:
    raise RuntimeError('No active viewport; no changes made.')
try:
    view = Gf.Matrix4d(vp.view)
    projection = Gf.Matrix4d(vp.projection)
except Exception as e:
    raise RuntimeError('The active viewport projection is unavailable; no changes made: ' + str(e))
if abs(view.GetDeterminant()) < 1e-12:
    raise RuntimeError('The active camera transform is invalid; no changes made.')
cam_world = view.GetInverse()
forward = cam_world.TransformDir(Gf.Vec3d(0,0,-1))
right = Gf.Cross(forward, Gf.Vec3d(0,1,0))
if right.GetLength() < 1e-6:
    raise RuntimeError('Camera is looking vertically; no changes made.')
right.Normalize()

def project(point):
    q = Gf.Vec4d(point[0],point[1],point[2],1) * view * projection
    if q[3] <= 1e-6:
        raise RuntimeError('Part of the meter or deck is behind the camera; no changes made.')
    return (q[0]/q[3], q[1]/q[3])

def corners(lo, hi):
    return [Gf.Vec3d(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]

def rect(points):
    p = [project(v) for v in points]
    return (min(x for x,y in p),max(x for x,y in p),min(y for x,y in p),max(y for x,y in p))

def overlap(a,b):
    return max(a[0],b[0]) < min(a[1],b[1]) and max(a[2],b[2]) < min(a[3],b[3])

size = UsdGeom.Cube(body).GetSizeAttr().Get(Usd.TimeCode(0))
if not size or float(size) <= 0:
    raise RuntimeError('The meter panel dimensions are unavailable; no changes made.')
half = float(size)/2.0
panel_world = UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(body)
panel = [panel_world.Transform(v) for v in corners(Gf.Vec3d(-half),Gf.Vec3d(half))]
center = panel_world.Transform(Gf.Vec3d(0,0,0))
cx = project(center)[0]
probe = project(center+right*100.0)[0]
if abs(probe-cx) < 1e-8:
    raise RuntimeError('Cannot move the meter across this camera view; no changes made.')
deck_rects = []
for t in (0,700):
    b = UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(deck).ComputeAlignedRange()
    if b.IsEmpty():
        raise RuntimeError('Cannot measure the overlook; no changes made.')
    deck_rects.append(rect(corners(b.GetMin(),b.GetMax())))

chosen = None
for fraction in (0.21,0.18,0.24,0.15,0.27,0.30):
    dx = (2.0*fraction-1.0-cx)*100.0/(probe-cx)
    if abs(dx) > 10000:
        continue
    delta = right*dx
    r = rect([v+delta for v in panel])
    if r[0] < -.96 or r[1] > .96 or r[2] < -.96 or r[3] > .96:
        continue
    if any(overlap(r,d) for d in deck_rects):
        continue
    chosen = (fraction,delta,r)
    break
if chosen is None:
    raise RuntimeError('No proposed position kept the meter in view and clear of the deck at frames 0 and 700. No changes made; adjust the camera or position the meter manually.')
fraction,delta,panel_rect = chosen
try:
    translate.Set(type(default)(*(default[i]+delta[i] for i in range(3))))
    for t,v in zip(times,values):
        if not translate.Set(type(v)(*(v[i]+delta[i] for i in range(3))),Usd.TimeCode(t)):
            raise RuntimeError('Could not update the position at frame %s' % t)
except Exception:
    translate.Set(default,Usd.TimeCode.Default())
    for t,v in zip(times,values):
        translate.Set(v,Usd.TimeCode(t))
    raise
print('Meter positioned near %.0f%% of the viewport width.' % (fraction*100))
print('Height, support geometry, and all eight fixed position samples were preserved.')
print('Check the viewport at 0 and 700, including bridge and 3D clearance. Scene not saved.')
