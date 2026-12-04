"""Layer textured rock assets along the foreground shoreline, without saving."""
from pxr import Gf, Sdf, Usd, UsdGeom
import math
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
_spec=spec_from_file_location('coastal_rock_grounding',str(Path(__file__).with_name('coastal_rock_grounding.py')))
base_shore=module_from_spec(_spec)
_spec.loader.exec_module(base_shore)

LAND = Sdf.Path('/World/Waterfront_Reference_Models/Shore_land_base')
ROCKS = Sdf.Path('/World/ForegroundTexturedShoreRocks')
SOURCES = (Sdf.Path('/World/Moss_Rock_14_Free_Rock_Pack_Vol'),
           Sdf.Path('/World/Moss_Rock_06_Free_Rock_Pack_Vol'))

def preflight(stage):
    if not stage or stage.GetEditTarget().GetLayer()!=stage.GetRootLayer():
        raise RuntimeError('Open the waterfront scene and select its editable root layer.')
    if stage.GetPrimAtPath(ROCKS):
        raise RuntimeError('The textured shoreline rocks are already installed.')
    land=stage.GetPrimAtPath(LAND); world=stage.GetPrimAtPath('/World')
    if not land or not land.IsLoaded() or not world:
        raise RuntimeError('The foreground shoreline is not loaded.')
    lm=UsdGeom.XformCache(0).GetLocalToWorldTransform(land)
    if (lm.TransformDir(Gf.Vec3d(0,0,1))-Gf.Vec3d(0,100,0)).GetLength()>.01:
        raise RuntimeError('The shoreline orientation differs from the expected scene.')
    old=stage.GetPrimAtPath(base_shore.NEW)
    base_plan=None if old else base_shore.preflight(stage)
    if old:
        base=stage.GetPrimAtPath(base_shore.BASE)
        if base and UsdGeom.Imageable(base).ComputeVisibility()==UsdGeom.Tokens.invisible:
            pass
        else:
            raise RuntimeError('The original shoreline is still visible; please share the Script Editor output.')
    box=UsdGeom.BBoxCache(0,[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False)
    sources=[]
    for path in SOURCES:
        p=stage.GetPrimAtPath(path)
        if not p or not p.IsLoaded(): raise RuntimeError('An existing shoreline rock asset is not loaded: '+str(path))
        b=box.ComputeWorldBound(p).ComputeAlignedRange()
        if b.IsEmpty() or min(b.GetSize())<=0: raise RuntimeError('Could not measure rock asset: '+str(path))
        m=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
        sources.append((path,b,m))
    return {'stage':stage,'land_m':lm,'world_inv':UsdGeom.XformCache(0).GetLocalToWorldTransform(world).GetInverse(),
            'sources':sources,'base_plan':base_plan,'applied':False}

def apply(stage,plan):
    if plan['stage']!=stage or plan['applied'] or stage.GetPrimAtPath(ROCKS):
        raise RuntimeError('The shoreline update cannot be applied twice.')
    if plan['base_plan']:
        base_shore.apply(stage,plan['base_plan'])
    try:
        UsdGeom.Xform.Define(stage,ROCKS)
        for i in range(17):
            path,b,m=plan['sources'][i%2]
            size=b.GetSize(); center=b.GetMidpoint()
            # Keep tops just below the existing promenade. Their bases meet
            # the water, and their irregular forms conceal the sloping bank.
            scale=min(1.0, 82.0/size[1]) * (0.90 + .10*math.sin(i*1.7))
            y=-14.2+i*(28.4/16)
            target=plan['land_m'].Transform(Gf.Vec3d(-7.0 + .15*math.sin(i*1.9),y,.10))
            target=Gf.Vec3d(target[0], 89.0, target[2])
            adjust=(Gf.Matrix4d(1).SetTranslate(-Gf.Vec3d(center)) *
                    Gf.Matrix4d(1).SetScale(scale) *
                    Gf.Matrix4d(1).SetTranslate(target))
            rock=UsdGeom.Xform.Define(stage,ROCKS.AppendChild('Rock_%02d'%i))
            if not rock.GetPrim().GetReferences().AddInternalReference(path):
                raise RuntimeError('Could not duplicate rock '+str(path))
            x=UsdGeom.Xformable(rock.GetPrim()); x.ClearXformOpOrder()
            x.AddTransformOp(opSuffix='shorePlacement').Set(m * adjust * plan['world_inv'])
        if not stage.GetPrimAtPath(ROCKS.AppendChild('Rock_16')):
            raise RuntimeError('The shoreline rocks did not compose.')
        plan['applied']=True
    except Exception:
        rollback(stage,plan)
        raise
    print('Added existing textured rocks along the foreground bank. Preview the shoreline in the viewport.')

def rollback(stage,plan):
    if plan['stage']!=stage: raise RuntimeError('Invalid shoreline rollback plan.')
    if stage.GetPrimAtPath(ROCKS): stage.RemovePrim(ROCKS)
    if plan['base_plan'] and plan['base_plan'].get('applied'): base_shore.rollback(stage,plan['base_plan'])
    plan['applied']=False
