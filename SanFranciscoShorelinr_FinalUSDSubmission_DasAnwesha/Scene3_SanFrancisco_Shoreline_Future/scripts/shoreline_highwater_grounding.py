"""Regrade the existing illustrative shoreline for the 2100 water level.

Import is read-only.  The coordinator calls preflight/apply/rollback.  The
bank gets a modest terrain ridge; city and water positions are unchanged.
No real elevation or flood-simulation accuracy is implied.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, Vt

COAST = Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront')
LAND = COAST.AppendChild('CoastalLand')
BANK = COAST.AppendChild('RaisedCoastalBank')
CITY = COAST.AppendChild('CityPlacement')
SLOPE = Sdf.Path('/Illustrative_SF_ShoreGround/SlopingShore')
WATER = Sdf.Path('/World/Water')
BRIDGE = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
MARKER = 'userProperties:highWaterGrounded20261122'
TIMES = [float(t) for t in range(0,1401,200)] + [1520.0]
RISE = [0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]
PURPOSES = [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]

def _bounds(prim,t):
    b = UsdGeom.BBoxCache(Usd.TimeCode(t),PURPOSES,useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(prim.GetPath()))
    return Gf.Vec3d(b.GetMin()),Gf.Vec3d(b.GetMax())

def _snapshot_attr(stage,attr):
    root=stage.GetRootLayer()
    if not attr or attr.GetTimeSamples(): raise RuntimeError('Expected a static shoreline attribute.')
    stack=attr.GetPropertyStack()
    spec=root.GetAttributeAtPath(attr.GetPath())
    if not stack or stack[0].layer != root or not spec or not spec.HasInfo('default'):
        raise RuntimeError('A stronger layer or unexpected source controls '+str(attr.GetPath()))
    value=attr.Get(Usd.TimeCode.Default())
    if value is None: raise RuntimeError('Cannot read '+str(attr.GetPath()))
    return value

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetTimeCodesPerSecond()-60.)>1e-8 or abs(stage.GetEndTimeCode()-1520.)>1e-8:
        raise RuntimeError('Expected the 0–1520 forward-only timeline.')
    coast=stage.GetPrimAtPath(COAST);land=stage.GetPrimAtPath(LAND);bank=stage.GetPrimAtPath(BANK)
    city=stage.GetPrimAtPath(CITY);slope=stage.GetPrimAtPath(SLOPE);water=stage.GetPrimAtPath(WATER);bridge=stage.GetPrimAtPath(BRIDGE)
    if not all((coast,land,bank,city,slope,water,bridge)) or not land.IsA(UsdGeom.Mesh) or not bank.IsA(UsdGeom.Mesh) or not slope.IsA(UsdGeom.Mesh):
        raise RuntimeError('Expected city land, bank, shoreline, water or bridge was not found.')
    if coast.GetAttribute(MARKER): raise RuntimeError('This shoreline adjustment is already installed.')
    slope_attr=UsdGeom.Mesh(slope).GetPointsAttr()
    original_slope=_snapshot_attr(stage,slope_attr)
    if len(original_slope)!=28: raise RuntimeError('Existing shoreline geometry differs from the expected setup.')
    land_top=_bounds(land,0)[1][1]
    water_attr=water.GetAttribute('xformOp:translate')
    if not water_attr or water_attr.GetTimeSamples()!=TIMES: raise RuntimeError('Water timeline differs from the expected setup.')
    water_values=[water_attr.Get(Usd.TimeCode(t)) for t in TIMES]
    if any(v is None for v in water_values): raise RuntimeError('Water positions unavailable.')
    for value,rise in zip(water_values,RISE):
        if abs(value[1]-water_values[0][1]-rise)>.001: raise RuntimeError('Water height differs from the expected data.')
    water_bounds=[_bounds(water,t) for t in (0,1400,1520)]
    if not (0 < land_top-water_bounds[-1][1][1] < 50):
        raise RuntimeError('The existing shoreline elevation differs from expected.')
    slope_world=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(slope)
    if any(abs(slope_world[i][j]-(1. if i==j else 0.))>1e-6 for i in range(4) for j in range(4)):
        raise RuntimeError('The slope has an unexpected transform.')
    # The old slope was generated as four equal-length strips.  Its first
    # row touches the land and its final row lies inside the water mesh.
    land_points=UsdGeom.Mesh(land).GetPointsAttr().Get()
    land_m=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    if not land_points or len(land_points)!=17: raise RuntimeError('The original shoreline outline differs.')
    edge=[land_m.Transform(Gf.Vec3d(p)) for p in land_points[1:]]
    first=[Gf.Vec3d(p) for p in original_slope[:7]]
    if any(min((p-q).GetLength() for q in edge)>.1 for p in first):
        raise RuntimeError('The bank no longer meets the city land.')
    water_min,water_max=water_bounds[0]
    final=[Gf.Vec3d(p) for p in original_slope[-7:]]
    if any(not (water_min[0]-1 <= p[0] <= water_max[0]+1 and water_min[2]-1 <= p[2] <= water_max[2]+1 and p[1]<water_max[1]) for p in final):
        raise RuntimeError('The bank no longer meets the water.')
    bridge_values=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge) for t in (0,660,1400,1520)]
    return {'stage':stage,'root':root,'coast':coast,'land':land,'bank':bank,'city':city,'slope':slope,'water':water,'bridge':bridge,
            'slope_attr':slope_attr,'slope_pts':original_slope,
            'water_values':water_values,'water_bounds':water_bounds,'bridge_values':bridge_values,
            'land_before':_bounds(land,0),'city_before':_bounds(city,0),'end':stage.GetEndTimeCode(),'applied':False}

def _restore(plan):
    for attr,value in ((plan['slope_attr'],plan['slope_pts']),):
        if not attr.Set(value,Usd.TimeCode.Default()): raise RuntimeError('Cannot restore '+str(attr.GetPath()))
    p=COAST.AppendProperty(MARKER);spec=plan['root'].GetAttributeAtPath(p);owner=plan['root'].GetPrimAtPath(COAST)
    if spec and owner: owner.RemoveProperty(spec)
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied'): raise RuntimeError('Invalid or already applied shoreline plan.')
    try:
        slope=list(plan['slope_pts'])
        # Both edges stay fixed.  The two interior strips form a smooth,
        # broad coastal berm that remains exposed at the high-water level.
        for row,height in enumerate((0.,300.,200.,0.)):
            for i in range(7):
                j=row*7+i;p=slope[j];slope[j]=Gf.Vec3f(p[0],p[1]+height,p[2])
        if not plan['slope_attr'].Set(Vt.Vec3fArray(slope)): raise RuntimeError('Could not regrade the shoreline.')
        land_after=_bounds(plan['land'],0);city_after=_bounds(plan['city'],0)
        if any((land_after[j]-plan['land_before'][j]).GetLength()>.01 or (city_after[j]-plan['city_before'][j]).GetLength()>.01 for j in (0,1)):
            raise RuntimeError('The city or land moved unexpectedly.')
        if min(float(p[1]) for p in slope[7:21]) < plan['water_bounds'][-1][1][1] + 50.:
            raise RuntimeError('The shoreline berm remains too low at 2100.')
        for i in range(7):
            if abs(slope[i][1]-land_after[1][1])>.1: raise RuntimeError('The upper slope is no longer aligned to land.')
            if (Gf.Vec3d(slope[-7+i])-Gf.Vec3d(plan['slope_pts'][-7+i])).GetLength()>.01: raise RuntimeError('The water-side edge changed.')
        for k,t in enumerate((0,1400,1520)):
            current=_bounds(plan['water'],t)
            if any((current[j]-plan['water_bounds'][k][j]).GetLength()>.001 for j in (0,1)):
                raise RuntimeError('Water geometry changed unexpectedly.')
        for k,t in enumerate((0,660,1400,1520)):
            m=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(plan['bridge'])
            if any(abs(m[i][j]-plan['bridge_values'][k][i][j])>1e-6 for i in range(4) for j in range(4)):
                raise RuntimeError('Bridge animation changed unexpectedly.')
        if stage.GetEndTimeCode()!=plan['end']: raise RuntimeError('Timeline changed unexpectedly.')
        marker=plan['coast'].CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True)
        if not marker.Set(True): raise RuntimeError('Cannot record shoreline adjustment.')
        plan['applied']=True
    except Exception:
        _restore(plan)
        raise
    print('Added a broad low coastal berm to the existing sloped shoreline.')
    print('City, water, bridge, and timeline unchanged. Terrain height is illustrative.')

def rollback(stage,plan):
    if plan.get('stage')!=stage or not plan.get('applied'): raise RuntimeError('No applied shoreline update to restore.')
    _restore(plan)
