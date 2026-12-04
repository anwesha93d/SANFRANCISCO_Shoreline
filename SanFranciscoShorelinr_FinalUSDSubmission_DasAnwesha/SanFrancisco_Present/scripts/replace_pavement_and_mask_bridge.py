"""Install the project's textured sidewalk and cover the nearby bridge end.

Run while SanFrancisco_Present.usd is open in Omniverse's Script Editor.
The original promenade slab is hidden, not deleted. Save only after review.
"""
from pathlib import Path
from math import ceil
from pxr import Usd, UsdGeom, Sdf, Gf

SIDEWALK = 'HQ_free_long_sidewalk_3.usdz'
HILL = 'FREE_Sandy_Rock_Hill.usdz'
ROOT = '/World/Present_Foundation'
BRIDGE = '/World/Golden_Gate_Bridge_Connected'


def asset_bounds(path):
    s = Usd.Stage.Open(str(path), load=Usd.Stage.LoadAll)
    if not s or not s.GetDefaultPrim():
        raise RuntimeError('Unable to open asset: ' + str(path))
    if UsdGeom.GetStageUpAxis(s) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(s)-0.01)>1e-8:
        raise RuntimeError('Unexpected asset axes or units: ' + str(path))
    c = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    b = c.ComputeWorldBound(s.GetDefaultPrim()).ComputeAlignedBox()
    if b.IsEmpty(): raise RuntimeError('No geometry found: ' + str(path))
    return b


def run(stage):
    if not stage: raise RuntimeError('Open the present USD first.')
    root_layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root_layer:
        raise RuntimeError('Select the present USD root layer as the edit target.')
    if not root_layer.realPath or Path(root_layer.realPath).name.lower() != 'sanfrancisco_present.usd':
        raise RuntimeError('Open SanFrancisco_Present.usd before running.')
    if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected Y-up, centimetre stage.')
    sidewalk = Path(root_layer.realPath).parent / 'assets' / SIDEWALK
    hill = Path(root_layer.realPath).parent / 'assets' / HILL
    if not sidewalk.exists() or not hill.exists():
        raise RuntimeError('Missing sidewalk or shoreline hill in the present assets folder.')
    walk = stage.GetPrimAtPath(ROOT + '/Promenade_Base')
    world = stage.GetPrimAtPath('/World')
    bridge = stage.GetPrimAtPath(BRIDGE)
    if not walk or not world or not bridge:
        raise RuntimeError('Present promenade or bridge not found.')
    if stage.GetPrimAtPath(ROOT + '/Textured_Sidewalk') or stage.GetPrimAtPath(ROOT + '/Bridge_End_Shore'):
        raise RuntimeError('The sidewalk or bridge-end shoreline was already added.')
    stage.Load(Sdf.Path(BRIDGE))
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
    w = cache.ComputeRelativeBound(walk, world).ComputeAlignedBox()
    b = cache.ComputeRelativeBound(bridge, world).ComputeAlignedBox()
    a = asset_bounds(sidewalk); h = asset_bounds(hill)
    if w.IsEmpty() or b.IsEmpty(): raise RuntimeError('Promenade or bridge has empty bounds.')
    mn, mx = w.GetMin(), w.GetMax()
    amin, amax = a.GetMin(), a.GetMax()
    dx, dz = amax[2]-amin[2], amax[0]-amin[0]
    if dx <= 0 or dz <= 0: raise RuntimeError('Sidewalk asset has invalid dimensions.')
    cols, rows = int(ceil((mx[0]-mn[0])/dx)), int(ceil((mx[2]-mn[2])/dz))
    if cols*rows > 500 or cols*rows < 1:
        raise RuntimeError('Unexpected pavement size; stopped before creating tiles.')
    cell_x = (mx[0]-mn[0])/cols; cell_z = (mx[2]-mn[2])/rows
    sx = cell_x/dx; sz = cell_z/dz
    group_path = ROOT + '/Textured_Sidewalk'
    shore_path = ROOT + '/Bridge_End_Shore'
    old_visibility = UsdGeom.Imageable(walk).GetVisibilityAttr().Get()
    try:
        UsdGeom.Xform.Define(stage, group_path)
        for i in range(cols):
            for j in range(rows):
                x = mn[0] + (i+.5)*cell_x
                z = mn[2] + (j+.5)*cell_z
                p = UsdGeom.Xform.Define(stage, '%s/Sidewalk_%02d_%02d' % (group_path,i,j))
                p.AddTranslateOp().Set(Gf.Vec3d(x-sx*(amin[2]+amax[2])/2,
                                               mx[1]-amax[1],
                                               z+sz*(amin[0]+amax[0])/2))
                p.AddScaleOp().Set(Gf.Vec3f(sx,1,sz))
                p.AddRotateYOp().Set(90.0)
                model = stage.DefinePrim(p.GetPath().AppendChild('Model'), 'Xform')
                model.GetReferences().AddReference('./assets/' + SIDEWALK)
                model.SetInstanceable(True)
        # The closest end of this bridge is beside the low-Z pavement edge.
        # Reuse the real hill as a small land bank without entering the walkway.
        hmin, hmax = h.GetMin(), h.GetMax()
        bridge_mid_x = (b.GetMin()[0] + b.GetMax()[0])/2
        land = UsdGeom.Xform.Define(stage, shore_path)
        land.AddTranslateOp().Set(Gf.Vec3d(
            bridge_mid_x - (hmin[0]+hmax[0])/2,
            -20.0-hmin[1],
            mn[2]-100.0-hmax[2],
        ))
        model=stage.DefinePrim(land.GetPath().AppendChild('Hill'), 'Xform')
        model.GetReferences().AddReference('./assets/' + HILL)
        model.SetInstanceable(True)
        UsdGeom.Imageable(walk).MakeInvisible()
    except Exception:
        stage.RemovePrim(group_path); stage.RemovePrim(shore_path)
        UsdGeom.Imageable(walk).GetVisibilityAttr().Set(old_visibility or UsdGeom.Tokens.inherited)
        raise
    print('Added %d sidewalk sections and a shoreline bank by the bridge.' % (cols*rows))
    print('The old pavement is hidden, not deleted. Review the placement, then save the USD manually.')


if __name__ == '__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
