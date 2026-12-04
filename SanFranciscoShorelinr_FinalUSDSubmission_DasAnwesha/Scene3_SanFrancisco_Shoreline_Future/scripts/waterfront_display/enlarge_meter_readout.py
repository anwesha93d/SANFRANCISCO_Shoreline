"""Enlarge and highlight the existing animated sea-level readout.

Only static display geometry and label material bindings are changed; the
referenced display asset, numbers, graph, location, and time samples remain.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

DISPLAY = Sdf.Path('/SeaLevelDisplay_Installed')
YEAR_CENTERS = (-191., -155., -119., -83.)
RISE_CENTERS = (-191., -155., -119., -66.)
MARKER = 'userProperties:readoutEnlarged20261122'
FACTOR = 1.20

def _snapshot(stage):
    """Capture all composed animation in the display and core scene timing."""
    root = stage.GetPrimAtPath(DISPLAY)
    values = []
    for p in Usd.PrimRange(root):
        for attr in p.GetAttributes():
            times = attr.GetTimeSamples()
            if times:
                values.append((str(attr.GetPath()), tuple(times),
                    tuple(attr.Get(Usd.TimeCode(t)) for t in (0, 320, 528, 800, 1120, 1180, 1240))))
    return (stage.GetStartTimeCode(), stage.GetEndTimeCode(), stage.GetTimeCodesPerSecond(), values)

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode() != 0 or stage.GetEndTimeCode() != 1240 or stage.GetTimeCodesPerSecond() != 60:
        raise RuntimeError('Expected the 0–1240 waterfront timeline.')
    display = stage.GetPrimAtPath(DISPLAY)
    if not display or not display.IsLoaded(): raise RuntimeError('The digital display is missing or unloaded.')
    if display.GetAttribute(MARKER): raise RuntimeError('The larger readout is already installed.')
    material = UsdShade.Material(stage.GetPrimAtPath(DISPLAY.AppendPath('Looks/DisplayLight')))
    if not material: raise RuntimeError('The original cyan display material is unavailable.')
    segments = []
    for prefix, centers, bottom in (('Year', YEAR_CENTERS, 181.), ('Rise', RISE_CENTERS, 110.)):
        for index, center in enumerate(centers):
            for segment in 'abcdefg':
                path = DISPLAY.AppendChild('%s_%d_%s' % (prefix, index, segment))
                p = stage.GetPrimAtPath(path)
                if not p or not p.IsA(UsdGeom.Cube): raise RuntimeError('Missing display digit '+str(path))
                xf = UsdGeom.Xformable(p)
                ops = xf.GetOrderedXformOps()
                if [str(op.GetOpName()) for op in ops] != ['xformOp:translate', 'xformOp:scale']:
                    raise RuntimeError('Unexpected display digit transform '+str(path))
                tr, sc = (op.GetAttr() for op in ops)
                if tr.GetTimeSamples() or sc.GetTimeSamples(): raise RuntimeError('Animated digit dimensions '+str(path))
                for attr in (tr, sc):
                    stack = attr.GetPropertyStack()
                    if not stack or stack[0].layer == stage.GetSessionLayer():
                        raise RuntimeError('A session override controls '+str(attr.GetPath()))
                t=tr.Get(); s=sc.Get()
                if t is None or s is None: raise RuntimeError('Missing digit geometry '+str(path))
                segments.append((tr, sc, Gf.Vec3d(center+(t[0]-center)*FACTOR,
                    bottom+(t[1]-bottom)*FACTOR, t[2]), Gf.Vec3f(s[0]*FACTOR, s[1]*FACTOR, s[2])))
    labels=[]
    for name, factor in (('YearLabel',2.0), ('RiseLabel',1.9), ('Subtitle',1.35)):
        path=DISPLAY.AppendPath('Labels/'+name); p=stage.GetPrimAtPath(path)
        if not p or not p.IsA(UsdGeom.Mesh): raise RuntimeError('Missing display label '+str(path))
        xf=UsdGeom.Xformable(p); ops=xf.GetOrderedXformOps()
        if [str(op.GetOpName()) for op in ops] != ['xformOp:translate'] or p.GetAttribute('xformOp:scale'):
            raise RuntimeError('Unexpected label transform '+str(path))
        order=xf.GetXformOpOrderAttr()
        for a in (order,ops[0].GetAttr()):
            stack=a.GetPropertyStack()
            if a.GetTimeSamples() or not stack or stack[0].layer == stage.GetSessionLayer():
                raise RuntimeError('Unexpected label override '+str(a.GetPath()))
        labels.append((p, factor))
    snap=_snapshot(stage)
    if len(snap[-1]) < 50: raise RuntimeError('Expected animated display values are missing.')
    return {'stage':stage, 'root':root, 'before':root.ExportToString(), 'display':display,
        'segments':segments, 'labels':labels, 'material':material, 'animation':snap}

def rollback(stage, plan):
    root=plan['root']
    if plan['stage'] != stage or not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore stage. Do not save.')

def apply(stage, plan):
    if plan['stage'] != stage or stage.GetPrimAtPath(DISPLAY).GetAttribute(MARKER):
        raise RuntimeError('Display or stage changed after the check.')
    try:
        for tr, sc, new_t, new_s in plan['segments']:
            if not tr.Set(new_t) or not sc.Set(new_s): raise RuntimeError('Could not enlarge a digit.')
        for p, factor in plan['labels']:
            if not UsdGeom.Xformable(p).AddScaleOp().Set(Gf.Vec3f(factor,factor,1)):
                raise RuntimeError('Could not enlarge a label.')
            if not UsdShade.MaterialBindingAPI.Apply(p).Bind(plan['material']):
                raise RuntimeError('Could not highlight a label.')
            bound, _ = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()
            if not bound or bound.GetPath() != plan['material'].GetPath():
                raise RuntimeError('A stronger material overrides the label highlight.')
        if not plan['display'].CreateAttribute(MARKER, Sdf.ValueTypeNames.Bool, custom=True).Set(True):
            raise RuntimeError('Could not record the display update.')
        if _snapshot(stage) != plan['animation']:
            raise RuntimeError('Display animation or timeline changed unexpectedly.')
    except Exception:
        rollback(stage, plan)
        raise
    print('Larger year and rise numbers, highlighted labels; animated values and graph unchanged.')
