"""Replace the mismatched green foreground block with a rocky shoreline.

This module provides preflight/apply/rollback for a combined scene update.
It changes no existing animations and never edits the referenced source asset.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

LAND=Sdf.Path('/World/Waterfront_Reference_Models/Shore_land_base')
BASE=LAND.AppendChild('Cube_044')
OLD_WALL=LAND.AppendChild('CoastalStoneFacing')
NEW=LAND.AppendChild('NaturalRockShore')
TIMES=[float(i) for i in range(0,1401,200)]+[1520.0]
RISE=[0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]

def _saved_visibility(stage,prim):
    root=stage.GetRootLayer()
    attr=UsdGeom.Imageable(prim).GetVisibilityAttr()
    if attr.GetTimeSamples(): raise RuntimeError('Animated visibility cannot be safely replaced: '+str(prim.GetPath()))
    for opinion in attr.GetPropertyStack():
        if opinion.layer == stage.GetSessionLayer() and opinion.HasInfo('default'):
            raise RuntimeError('A session override controls visibility: '+str(prim.GetPath()))
    if UsdGeom.Imageable(prim).ComputeVisibility(Usd.TimeCode(0))==UsdGeom.Tokens.invisible:
        raise RuntimeError('The original foreground object is already hidden: '+str(prim.GetPath()))
    spec=root.GetAttributeAtPath(attr.GetPath())
    had_spec=bool(spec)
    had_default=spec.HasInfo('default') if spec else False
    return {'attr':attr,'path':attr.GetPath(),'had_spec':had_spec,'had_default':had_default,
            'default':spec.GetInfo('default') if had_default else None}

def _restore_visibility(stage,item):
    root=stage.GetRootLayer(); spec=root.GetAttributeAtPath(item['path'])
    if item['had_default']:
        if not spec: raise RuntimeError('Cannot restore '+str(item['path']))
        spec.SetInfo('default',item['default'])
    elif spec and not item['had_spec']:
        owner=root.GetPrimAtPath(item['path'].GetPrimPath())
        if owner: owner.RemoveProperty(spec)
    elif spec and spec.HasInfo('default'):
        spec.ClearInfo('default')

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront stage first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    if abs(stage.GetEndTimeCode()-1520.)>1e-6: raise RuntimeError('Expected the forward 0–1520 timeline.')
    land=stage.GetPrimAtPath(LAND); base=stage.GetPrimAtPath(BASE)
    wall=stage.GetPrimAtPath(OLD_WALL);water=stage.GetPrimAtPath('/World/Water')
    bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    path=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/FIXED_curved_promenade')
    if not land or not land.IsLoaded() or not base or not base.IsA(UsdGeom.Mesh) or not all((water,bridge,deck,path)):
        raise RuntimeError('Expected foreground base, walkway, deck or water missing.')
    if land.IsInstanceable() or land.IsInstanceProxy() or stage.GetPrimAtPath(NEW):
        raise RuntimeError('Land is instanced or the rocky shore already exists.')
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False).ComputeRelativeBound(base,land).ComputeAlignedRange()
    if bbox.IsEmpty(): raise RuntimeError('Cannot measure the foreground base.')
    lo,hi=bbox.GetMin(),bbox.GetMax()
    if any(abs(lo[i]-v)>.03 for i,v in enumerate((-6.5,-15.,-.5))) or any(abs(hi[i]-v)>.03 for i,v in enumerate((6.5,15.,.5))):
        raise RuntimeError('Foreground land dimensions differ from expected.')
    m=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    if abs(m.GetDeterminant())<1e-9 or (m.TransformDir(Gf.Vec3d(0,0,1))-Gf.Vec3d(0,100,0)).GetLength()>.01:
        raise RuntimeError('Unexpected foreground orientation or units.')
    for t in (660,1400,1520):
        mt=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(land)
        if any(abs(m[i][j]-mt[i][j])>1e-6 for i in range(4) for j in range(4)):
            raise RuntimeError('Foreground land moves over time.')
    snapshots=[]
    for prim in (water,bridge,deck):
        attr=prim.GetAttribute('xformOp:translate')
        if not attr or attr.GetTimeSamples()!=TIMES: raise RuntimeError('Expected water, bridge or deck animation is missing: '+str(prim.GetPath()))
        values=[attr.Get(Usd.TimeCode(t)) for t in TIMES]
        if any(v is None for v in values): raise RuntimeError('Could not read '+str(attr.GetPath()))
        if prim==water and any(abs(values[i][1]-values[0][1]-RISE[i])>.001 for i in range(len(TIMES))):
            raise RuntimeError('Water data differs from the expected projection.')
        snapshots.append((attr,values))
    visibility=[_saved_visibility(stage,base)]
    if wall and wall.IsActive(): visibility.append(_saved_visibility(stage,wall))
    return {'stage':stage,'land':land,'visibility':visibility,'snapshots':snapshots,
            'end':stage.GetEndTimeCode(),'applied':False}

def _material(stage,path,color):
    mat=UsdShade.Material.Define(stage,path); shader=UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.94)
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(0.)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat

def _mesh(stage,path,points,indices,material):
    obj=UsdGeom.Mesh.Define(stage,path)
    obj.CreatePointsAttr(Vt.Vec3fArray(points)); obj.CreateFaceVertexCountsAttr(Vt.IntArray([3]*(len(indices)//3)))
    obj.CreateFaceVertexIndicesAttr(Vt.IntArray(indices)); obj.CreateSubdivisionSchemeAttr('none')
    obj.CreateDoubleSidedAttr(True)
    UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(material)
    return obj

def rollback(stage,plan):
    if plan.get('stage')!=stage: raise RuntimeError('Invalid shoreline restoration plan.')
    if stage.GetPrimAtPath(NEW): stage.RemovePrim(NEW)
    for item in reversed(plan['visibility']): _restore_visibility(stage,item)
    plan['applied']=False

def apply(stage,plan):
    if plan.get('stage')!=stage or plan.get('applied') or stage.GetPrimAtPath(NEW):
        raise RuntimeError('Invalid or already-applied shoreline plan.')
    try:
        for item in plan['visibility']:
            if not item['attr'].Set(UsdGeom.Tokens.invisible): raise RuntimeError('Cannot hide '+str(item['path']))
        UsdGeom.Xform.Define(stage,NEW)
        looks=NEW.AppendChild('Looks')
        palette=[(.22,.22,.20),(.28,.27,.24),(.33,.32,.29),(.26,.26,.24),(.37,.35,.31),(.24,.25,.23)]
        materials=[_material(stage,looks.AppendChild('CoastalRock%02d'%i),color) for i,color in enumerate(palette)]
        # Local axes: X runs seaward, Y follows the waterfront, and Z is up.
        # Last two strips are kept just below the old land top, retaining a
        # continuous foundation underneath the existing promenade and foliage.
        rows=[(-8.55,-1.18),(-8.05,-.94),(-7.52,-.66),(-7.02,-.32),(-6.52,.08),(-5.85,.45),(-4.95,.48),(6.50,.48)]
        columns=41; points=[]
        for r,(x,z) in enumerate(rows):
            for i in range(columns):
                y=-15.+30.*i/(columns-1)
                edge_wave=(.16*math.sin(i*1.73)+.09*math.sin(i*.47)) if r<6 else 0.
                relief=(.08*math.sin(i*1.31+r*.8)+.045*math.sin(i*.57+r*1.77)) if 0<r<5 else 0.
                points.append(Gf.Vec3f(x+edge_wave,y,z+relief))
        faces=[[] for _ in palette]
        for r in range(len(rows)-1):
            for i in range(columns-1):
                a=r*columns+i; b=a+1; c=a+columns; d=c+1
                if (i+r)%2:
                    pairs=((a,b,c),(b,d,c))
                else:
                    pairs=((a,b,d),(a,d,c))
                for n,triangle in enumerate(pairs):
                    k=(i*13+r*7+n*3+(i//4))%len(palette)
                    faces[k].extend(triangle)
        for i,indices in enumerate(faces):
            _mesh(stage,NEW.AppendChild('ShoreSurface%02d'%i),points,indices,materials[i])
        # Faceted small rock clusters add an irregular silhouette near shore.
        rock_pts=[]; rock_indices=[]
        for i in range(31):
            y=-14.5+i*.96
            x=-7.14+.35*math.sin(i*2.31)
            # Interpolate terrain height at the x location and bury the lower
            # half; cap elevations stay below the promenade to avoid clutter.
            z=-.32+(x+7.02)*(.40/.50)
            z=max(-.80,min(.30,z))
            rx=.26+.08*(.5+.5*math.sin(i*1.4)); ry=.35+.12*(.5+.5*math.cos(i*1.7)); rz=.18+.06*(.5+.5*math.sin(i*.9))
            start=len(rock_pts)
            for j in range(8):
                a=math.pi*2*j/8
                wobble=1+.12*math.sin(i*2+j*1.9)
                rock_pts.append(Gf.Vec3f(x+rx*math.cos(a)*wobble,y+ry*math.sin(a)*wobble,z))
            rock_pts.append(Gf.Vec3f(x+.04*math.sin(i),y,z+rz))
            for j in range(8): rock_indices.extend((start+j,start+(j+1)%8,start+8))
        _mesh(stage,NEW.AppendChild('ShoreRocks'),rock_pts,rock_indices,materials[3])
        for attr,values in plan['snapshots']:
            if any(attr.Get(Usd.TimeCode(t))!=v for t,v in zip(TIMES,values)):
                raise RuntimeError('Existing motion changed: '+str(attr.GetPath()))
        if stage.GetEndTimeCode()!=plan['end']: raise RuntimeError('Timeline changed unexpectedly.')
        if not stage.GetPrimAtPath(NEW.AppendChild('ShoreSurface00')):
            raise RuntimeError('Rock shoreline did not compose.')
        plan['applied']=True
    except Exception:
        rollback(stage,plan)
        raise
    print('Replaced green block and prior seawall visually with an irregular coastal rock bank.')
    print('Walkway, foliage, water/bridge animation and timeline were preserved; the old geometry was hidden, not deleted.')

