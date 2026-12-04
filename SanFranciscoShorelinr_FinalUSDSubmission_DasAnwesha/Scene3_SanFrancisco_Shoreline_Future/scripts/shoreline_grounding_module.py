"""Bridge the visual gap between the static city shore and the water.

Provides preflight/apply/rollback for a coordinator.  The new bank is a
separate, approximate visual surface, not a georeferenced terrain model.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

PATH = Sdf.Path('/Illustrative_SF_ShoreGround')
LAND = Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand')
WATER = Sdf.Path('/World/Water')
BRIDGE = Sdf.Path('/World/Golden_Gate_Bridge_Connected')
PURPOSES = [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]

def _bound(prim,t):
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),PURPOSES,useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(prim.GetPath()))
    return Gf.Vec3d(b.GetMin()),Gf.Vec3d(b.GetMax())

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage.')
    if stage.GetPrimAtPath(PATH): raise RuntimeError('The shoreline grounding is already present.')
    land=stage.GetPrimAtPath(LAND);water=stage.GetPrimAtPath(WATER);bridge=stage.GetPrimAtPath(BRIDGE)
    if not land or not land.IsA(UsdGeom.Mesh) or not water or not bridge: raise RuntimeError('Expected city land, water, or bridge missing.')
    if UsdGeom.Imageable(land).ComputeVisibility(Usd.TimeCode(0))==UsdGeom.Tokens.invisible: raise RuntimeError('The city land is hidden.')
    if abs(stage.GetEndTimeCode()-1520)>1e-5: raise RuntimeError('Expected the forward-only timeline ending at 1520.')
    a=water.GetAttribute('xformOp:translate')
    times=[float(t) for t in range(0,1401,200)]+[1520.0]
    if not a or a.GetTimeSamples()!=times: raise RuntimeError('Water timeline differs from expected.')
    v=[a.Get(Usd.TimeCode(t)) for t in times]
    expected=[0,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]
    if any(abs(v[i][1]-v[0][1]-expected[i])>.001 for i in range(len(times))): raise RuntimeError('Water rise differs from expected.')
    points=UsdGeom.Mesh(land).GetPointsAttr().Get(Usd.TimeCode(0))
    if not points or len(points)!=17: raise RuntimeError('The shoreline outline differs from expected.')
    mat=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    if abs(mat.GetDeterminant())<1e-10: raise RuntimeError('The city shoreline transform is not invertible.')
    edge=[mat.Transform(Gf.Vec3d(p)) for p in points[1:]]
    lo,hi=_bound(water,0)
    city_min=min(p[0] for p in edge); city_max=max(p[0] for p in edge)
    if not (city_max<lo[0]-500 and city_max>lo[0]-10000): raise RuntimeError('The city-to-water gap differs from expected.')
    middle=(city_min+city_max)*.5
    chosen=[(i,p) for i,p in enumerate(edge) if p[0]>middle]
    indices=[i for i,p in chosen]
    if len(chosen)<3 or any(b!=a+1 for a,b in zip(indices,indices[1:])): raise RuntimeError('Cannot identify a continuous shoreline edge.')
    water_z_min,water_z_max=lo[2],hi[2]
    target_x=lo[0]+100.0
    water_y=hi[1]
    shore=[]
    previous_z=water_z_min+25.0
    for i,p in chosen:
        z=max(water_z_min+100.0,min(water_z_max-100.0,p[2]),previous_z+75.0)
        if z>water_z_max-100.0: raise RuntimeError('The shoreline edge cannot fit inside the water coverage.')
        shore.append((p,Gf.Vec3d(target_x,water_y-30.0,z)))
        previous_z=z
    if any(abs(p[1]-chosen[0][1][1])>.1 for i,p in chosen): raise RuntimeError('The city land is not level.')
    if max(q[2] for p,q in shore)-min(q[2] for p,q in shore)<500: raise RuntimeError('The water-side edge is too narrow.')
    cache=UsdGeom.XformCache(Usd.TimeCode(0))
    baseline=[_bound(water,t) for t in (0,1400,1520)]
    bridge_m=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(bridge) for t in (0,1400,1520)]
    return {'stage':stage,'water':water,'bridge':bridge,'shore':shore,'bounds':baseline,'bridge_m':bridge_m,'applied':False}

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied') or stage.GetPrimAtPath(PATH): raise RuntimeError('Invalid or already-applied shoreline plan.')
    try:
        UsdGeom.Xform.Define(stage,PATH)
        material=UsdShade.Material.Define(stage,PATH.AppendPath('Looks/CoastalEarth'))
        shader=UsdShade.Shader.Define(stage,material.GetPath().AppendChild('Preview'))
        shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.20,.27,.19))
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.96)
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        rows=(0.0,.32,.70,1.0); n=len(plan['shore']); points=[]
        for t in rows:
            for i,(a,b) in enumerate(plan['shore']):
                p=a*(1-t)+b*t
                p[1]+=math.sin(i*1.7)*12.0*math.sin(math.pi*t)
                points.append(Gf.Vec3f(p))
        faces=[]
        for row in range(len(rows)-1):
            for i in range(n-1):
                a=row*n+i; b=a+1; faces.extend([a,b,b+n,a+n])
        mesh=UsdGeom.Mesh.Define(stage,PATH.AppendChild('SlopingShore'))
        mesh.CreatePointsAttr(Vt.Vec3fArray(points));mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4]*(len(faces)//4)));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(faces));mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
        for k,t in enumerate((0,1400,1520)):
            actual=_bound(plan['water'],t)
            if any((actual[j]-plan['bounds'][k][j]).GetLength()>.001 for j in (0,1)): raise RuntimeError('Water changed unexpectedly.')
            now=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(plan['bridge'])
            if any(abs(now[i][j]-plan['bridge_m'][k][i][j])>1e-6 for i in range(4) for j in range(4)): raise RuntimeError('Bridge changed unexpectedly.')
        plan['applied']=True
    except Exception:
        stage.RemovePrim(PATH)
        raise
    print('Added an illustrative sloping shoreline connecting city land to water coverage.')

def rollback(stage,plan):
    if plan.get('stage')!=stage or not plan.get('applied'): raise RuntimeError('No shoreline grounding to remove.')
    if not stage.RemovePrim(PATH): raise RuntimeError('Could not remove the shoreline grounding.')
    plan['applied']=False
