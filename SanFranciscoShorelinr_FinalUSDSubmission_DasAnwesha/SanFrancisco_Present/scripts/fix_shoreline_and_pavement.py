"""Add future shoreline pieces and clear the bridge from the present pavement.

Run in Omniverse's Script Editor while SanFrancisco_Present.usd is open.
Changes are left unsaved so the user can inspect them before saving.
"""
from pathlib import Path
from pxr import Usd, UsdGeom, Sdf, Gf

FUTURE_RELATIVE = Path('Scene3_SanFrancisco_Shoreline_Future') / 'SanFrancisco_Waterfront_Partial_Working_20261126.usd'
BRIDGE = '/World/Golden_Gate_Bridge_Connected'
FOUNDATION = '/World/Present_Foundation'
SHORELINE = (
    '/World/FREE_Sandy_Rock_Hill',
    '/World/coastal_cliff_01_4k',
    '/SanFrancisco_City_Backdrop',
    '/Distant_Shore_Natural_Finish_20261126',
    '/Distant_Shore_Rock_Transition_20261123',
    '/Distant_Shore_Natural_Finish_20261123',
)
# The 20261126 name is optional; it is not present in every future revision.
OPTIONAL = {'/Distant_Shore_Natural_Finish_20261126'}
CLEARANCE_CM = 200.0  # 2 m along the promenade axis.


def run(stage, future_scene=None):
    if not stage:
        raise RuntimeError('Open SanFrancisco_Present.usd in Omniverse first.')
    if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-0.01) > 1e-8:
        raise RuntimeError('This script expects a Y-up scene using centimetres.')
    if stage.GetEditTarget().GetLayer() != stage.GetRootLayer():
        raise RuntimeError('Select the root USD layer as the Edit Target before running.')
    root = stage.GetRootLayer()
    if not root.realPath or Path(root.realPath).name.lower() != 'sanfrancisco_present.usd':
        raise RuntimeError('Open the SanFrancisco_Present.usd root stage before running.')
    future = Path(future_scene) if future_scene else Path(root.realPath).parent.parent / FUTURE_RELATIVE
    if not future.is_file():
        raise RuntimeError('Future scene not found: ' + str(future))
    world = stage.GetPrimAtPath('/World')
    bridge = stage.GetPrimAtPath(BRIDGE)
    foundation = stage.GetPrimAtPath(FOUNDATION)
    if not world or not bridge or not foundation:
        raise RuntimeError('Expected bridge or present foundation is missing; no changes made.')
    pavement = []
    for name in ('Seawall','Promenade_Base'):
        p = stage.GetPrimAtPath(FOUNDATION + '/' + name)
        if not p or not p.IsA(UsdGeom.Cube):
            raise RuntimeError('Expected cube not found: ' + name)
        ops = {op.GetOpName(): op for op in UsdGeom.Xformable(p).GetOrderedXformOps()}
        if set(ops) != {'xformOp:translate','xformOp:scale'}:
            raise RuntimeError(name + ' has a custom transform; no changes made.')
        size = UsdGeom.Cube(p).GetSizeAttr().Get()
        t = ops['xformOp:translate'].Get(); s = ops['xformOp:scale'].Get()
        if not size or not t or not s or s[0] <= 0:
            raise RuntimeError('Invalid pavement dimensions: ' + name)
        pavement.append((name,p,ops,float(size),t,s))

    # Bounds and the promenade dimensions are both measured in /World space.
    stage.Load(Sdf.Path(BRIDGE))
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    box = bounds.ComputeRelativeBound(bridge, world).ComputeAlignedBox()
    if box.IsEmpty():
        raise RuntimeError('The bridge has no loaded geometry; no changes made.')
    bridge_near_edge = box.GetMax()[0]
    new_start = bridge_near_edge + CLEARANCE_CM
    new_dimensions = []
    for name,p,ops,size,t,s in pavement:
        old_start = t[0] - size*s[0]/2.0
        old_end = t[0] + size*s[0]/2.0
        start = max(old_start, new_start)
        if start >= old_end - 100.0:
            raise RuntimeError(name + ' would become too short; no changes made.')
        new_dimensions.append((ops, t, s, (start+old_end)/2.0, (old_end-start)/size))

    source = Usd.Stage.Open(str(future), load=Usd.Stage.LoadNone)
    if not source:
        raise RuntimeError('Could not open the future scene; no changes made.')
    source_layer = source.GetRootLayer()
    for path in SHORELINE:
        if not source_layer.GetPrimAtPath(path) and path not in OPTIONAL:
            raise RuntimeError('Missing future shoreline piece: ' + path)
    present_dir = Path(root.realPath).parent
    for asset in ('FREE_Sandy_Rock_Hill.usdz','coastal_cliff_01_4k.usdc/coastal_cliff_01_4k.usdc','San_Francisco_California_USA.usdz'):
        if not (present_dir / 'assets' / asset).exists():
            raise RuntimeError('Missing present asset: ' + asset)

    copied=[]; already=[]
    try:
        for path in SHORELINE:
            if not source_layer.GetPrimAtPath(path): continue
            if stage.GetPrimAtPath(path):
                already.append(path); continue
            if not Sdf.CopySpec(source_layer, Sdf.Path(path), root, Sdf.Path(path)):
                raise RuntimeError('Could not copy shoreline: ' + path)
            copied.append(path)
        # Use the skyline asset already present in the current project folder.
        city_asset = stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/CityAsset')
        if '/SanFrancisco_City_Backdrop' in copied and city_asset:
            refs=city_asset.GetReferences(); refs.ClearReferences()
            refs.AddReference('./assets/San_Francisco_California_USA.usdz')
        for ops,t,s,new_center,new_scale in new_dimensions:
            ops['xformOp:translate'].Set(Gf.Vec3d(new_center,t[1],t[2]))
            ops['xformOp:scale'].Set(Gf.Vec3f(new_scale,s[1],s[2]))
    except Exception:
        # Avoid leaving a half-installed shoreline if an unexpected error occurs.
        for path in reversed(copied): stage.RemovePrim(path)
        for _,_,ops,_,t,s in pavement:
            ops['xformOp:translate'].Set(t); ops['xformOp:scale'].Set(s)
        raise
    print('PRESENT FIX: shoreline pieces added:',len(copied),'already present:',len(already))
    print('PRESENT FIX: pavement ends 2 m before the bridge. Inspect, then save the stage manually.')
    return copied


if __name__ == '__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
