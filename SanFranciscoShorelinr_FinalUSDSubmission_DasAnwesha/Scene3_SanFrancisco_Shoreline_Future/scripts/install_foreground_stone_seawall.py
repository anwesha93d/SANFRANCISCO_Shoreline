"""Cover the green vertical face under the promenade with a stone facing.

The new facing is a separate illustrative visual layer. The original land,
walkway, vegetation, rocks, city and all water/bridge animation are preserved.
No files are saved. Run once in the user's open Composer stage.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

LAND = Sdf.Path('/World/Waterfront_Reference_Models/Shore_land_base')
SOURCE = LAND.AppendChild('Cube_044')
FACING = LAND.AppendChild('CoastalStoneFacing')
TIMES = [float(i) for i in range(0,1401,200)] + [1520.0]
RISE = [0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112]
PURPOSES = [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy]

def _material(stage, path, color, roughness):
    mat = UsdShade.Material.Define(stage,path)
    shader = UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic', Sdf.ValueTypeNames.Float).Set(0.)
    shader.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(roughness)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat

def _cube(stage,path,position,size,material):
    cube = UsdGeom.Cube.Define(stage,path)
    cube.CreateSizeAttr(1.)
    cube.AddTranslateOp().Set(Gf.Vec3d(*position))
    cube.AddScaleOp().Set(Gf.Vec3f(*size))
    UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(material)
    return cube

def install(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first; no changes made.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer; no changes made.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter scene; no changes made.')
    if abs(stage.GetEndTimeCode()-1520.)>1e-8:
        raise RuntimeError('Expected the 0–1520 timeline; no changes made.')
    land=stage.GetPrimAtPath(LAND); base=stage.GetPrimAtPath(SOURCE)
    water=stage.GetPrimAtPath('/World/Water'); bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    deck=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    promenade=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/FIXED_curved_promenade')
    if not land or not base or not base.IsA(UsdGeom.Mesh) or not water or not bridge or not deck or not promenade or not land.IsLoaded():
        raise RuntimeError('Expected foreground land, walkway, deck, water or bridge missing; no changes made.')
    if land.IsInstanceProxy() or land.IsInstanceable() or stage.GetPrimAtPath(FACING):
        raise RuntimeError('The foreground land is instanced or facing already exists; no changes made.')
    if UsdGeom.Imageable(base).ComputeVisibility(Usd.TimeCode(0)) == UsdGeom.Tokens.invisible:
        raise RuntimeError('Original foreground base is hidden; no changes made.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),PURPOSES,useExtentsHint=False)
    bounds=cache.ComputeRelativeBound(base,land).ComputeAlignedRange()
    if bounds.IsEmpty(): raise RuntimeError('Cannot measure foreground base; no changes made.')
    lo,hi=bounds.GetMin(),bounds.GetMax()
    if any(abs(lo[i]-v)>.03 for i,v in enumerate((-6.5,-15.,-.5))) or any(abs(hi[i]-v)>.03 for i,v in enumerate((6.5,15.,.5))):
        raise RuntimeError('Foreground base shape has changed; no changes made.')
    matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(land)
    if abs(matrix.GetDeterminant())<1e-9 or (matrix.TransformDir(Gf.Vec3d(0,0,1))-Gf.Vec3d(0,100,0)).GetLength()>.01:
        raise RuntimeError('Foreground unit conversion or up axis differs; no changes made.')
    deck_box=cache.ComputeWorldBound(deck).ComputeAlignedRange()
    if deck_box.IsEmpty(): raise RuntimeError('Cannot measure deck; no changes made.')
    deck_center=deck_box.GetMidpoint()
    a=matrix.Transform(Gf.Vec3d(lo[0],0,0)); b=matrix.Transform(Gf.Vec3d(hi[0],0,0))
    dist=lambda p:(p[0]-deck_center[0])**2+(p[2]-deck_center[2])**2
    if dist(a)>=dist(b):
        raise RuntimeError('The expected waterside face points away from the deck; no changes made.')
    wa=water.GetAttribute('xformOp:translate'); ba=bridge.GetAttribute('xformOp:translate')
    if not wa or not ba or wa.GetTimeSamples()!=TIMES or ba.GetTimeSamples()!=TIMES:
        raise RuntimeError('Expected water and bridge animation is missing; no changes made.')
    w=[wa.Get(Usd.TimeCode(t)) for t in TIMES]; bvals=[ba.Get(Usd.TimeCode(t)) for t in TIMES]
    if any(x is None for x in w+bvals) or any(abs(w[i][1]-w[0][1]-RISE[i])>.001 for i in range(len(TIMES))):
        raise RuntimeError('Water heights differ from the expected data; no changes made.')
    land_matrices=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(land) for t in (0,660,1400,1520)]
    if any(any(abs(m[i][j]-land_matrices[0][i][j])>1e-6 for i in range(4) for j in range(4)) for m in land_matrices[1:]):
        raise RuntimeError('Foreground shoreline moves over time; no changes made.')
    promenade_bounds=cache.ComputeWorldBound(promenade).ComputeAlignedRange()
    cap_top=matrix.Transform(Gf.Vec3d(lo[0],0,hi[2]+.15))[1]
    if promenade_bounds.IsEmpty() or abs(cap_top-promenade_bounds.GetMax()[1])>4.:
        raise RuntimeError('Walkway height differs from the expected base; no changes made.')
    try:
        group=UsdGeom.Xform.Define(stage,FACING)
        group.GetPrim().SetCustomDataByKey('description','Illustrative stone facing. Existing land, planting and water are untouched.')
        looks=FACING.AppendChild('Looks')
        materials=[_material(stage,looks.AppendChild(name),color,.90) for name,color in (
            ('Mortar',(.14,.15,.14)), ('SlateA',(.29,.30,.28)), ('SlateB',(.33,.32,.29)),
            ('SlateC',(.37,.36,.33)), ('SlateD',(.31,.32,.30)), ('Coping',(.43,.42,.38)))]
        front=float(lo[0]); ymin=float(lo[1]); ymax=float(hi[1]); zmin=float(lo[2]); zmax=float(hi[2])
        width=ymax-ymin; height=zmax-zmin
        # Continuous backing conceals the green wall without changing it.
        _cube(stage,FACING.AppendChild('StoneBacking'),(front-.045,0,(zmin+zmax)/2),(.09,width,height),materials[0])
        # Two courses of restrained, matte stone panels with narrow mortar seams.
        count=24; gap=.018; step=width/count; row_height=height/2
        for row in range(2):
            for i in range(count):
                y=ymin+step*(i+.5); z=zmin+row_height*(row+.5)
                choice=1+((i*7+row*3+(i//6))%4)
                _cube(stage,FACING.AppendChild('Stone_%02d_%02d'%(row,i)),(front-.102,y,z),(.024,step-gap,row_height-gap),materials[choice])
        # Low cap matches the nearby paving elevation; no walkway or rock moves.
        _cube(stage,FACING.AppendChild('PavingEdgeCap'),(front-.035,0,zmax+.075),(.25,width+.08,.15),materials[5])
        # Return the same muted facing around the two short visible ends.
        for suffix,side in (('Left',ymin),('Right',ymax)):
            sign=-1. if side<0 else 1.
            _cube(stage,FACING.AppendChild('End_'+suffix),(0,side+sign*.045,(zmin+zmax)/2),(hi[0]-lo[0],.09,height),materials[2])
            _cube(stage,FACING.AppendChild('EndCap_'+suffix),(0,side+sign*.035,zmax+.075),(hi[0]-lo[0]+.1,.25,.15),materials[5])
        if not stage.GetPrimAtPath(FACING.AppendChild('Stone_00_00')):
            raise RuntimeError('The stone facing did not compose.')
        for i,t in enumerate(TIMES):
            if wa.Get(Usd.TimeCode(t))!=w[i] or ba.Get(Usd.TimeCode(t))!=bvals[i]:
                raise RuntimeError('Water or bridge animation changed at frame %s.'%t)
        if stage.GetEndTimeCode()!=1520.:
            raise RuntimeError('Timeline changed unexpectedly.')
    except Exception:
        stage.RemovePrim(FACING)
        print('Facing update failed; the added group was removed.')
        raise
    print('Added a muted stone seawall facing and low coping under the foreground promenade.')
    print('Original land, plants, rocks, walkway, city, water levels, and bridge animation remain unchanged.')
    print('The lower wall will be submerged as water rises. Scene not saved; inspect frames 0 and 1520.')

if __name__=='__main__':
    import omni.usd
    install(omni.usd.get_context().get_stage())
