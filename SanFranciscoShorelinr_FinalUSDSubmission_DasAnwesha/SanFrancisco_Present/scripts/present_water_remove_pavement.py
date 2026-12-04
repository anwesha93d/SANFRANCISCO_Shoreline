"""Hide generated pavement and give present water the future wave material.

Open SanFrancisco_Present.usd in Omniverse, set its root layer as Edit Target,
and run. The original water and pavement are hidden, not deleted. The new water
uses the original frame-zero height; it does not inherit future rise keyframes.
"""
from pathlib import Path
import shutil
from pxr import Usd, UsdGeom, UsdShade, Sdf

FUTURE_FOLDER = 'Scene3_SanFrancisco_Shoreline_Future'
FUTURE_USD = 'SanFrancisco_Waterfront_Partial_Working_20261126.usd'
MDL = 'Water_Soft_Gloss_20261126.mdl'
SOURCE_MATERIAL = '/World/Looks/Water_Blue_Ocean_Perlinwaves'
NEW_GROUP = '/World/Present_Water'
NEW_MATERIAL = NEW_GROUP + '/Ocean_Material'
NEW_WATER = NEW_GROUP + '/Water_Surface'

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root:
        raise RuntimeError('Set the present USD root layer as the edit target.')
    if not root.realPath or Path(root.realPath).name.lower()!='sanfrancisco_present.usd':
        raise RuntimeError('Open SanFrancisco_Present.usd before running.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimetre stage.')
    if stage.GetPrimAtPath(NEW_GROUP):
        raise RuntimeError('Present_Water already exists; no additional changes were made.')
    original=stage.GetPrimAtPath('/World/Water')
    if not original or not root.GetPrimAtPath('/World/Water'):
        raise RuntimeError('Expected /World/Water in the root layer.')
    translate=original.GetAttribute('xformOp:translate')
    if not translate: raise RuntimeError('The original water translation was not found.')
    initial_position=translate.Get(Usd.TimeCode(0))
    if initial_position is None: initial_position=translate.Get()
    if initial_position is None: raise RuntimeError('Could not determine the original water level.')
    project=Path(root.realPath).parent
    future=project.parent/FUTURE_FOLDER
    source_stage=Usd.Stage.Open(str(future/FUTURE_USD),load=Usd.Stage.LoadNone)
    mdl_source=future/'scripts'/MDL
    if not source_stage or not mdl_source.is_file():
        raise RuntimeError('Future scene or its water material was not found.')
    source_layer=source_stage.GetRootLayer()
    if not source_layer.GetPrimAtPath(SOURCE_MATERIAL):
        raise RuntimeError('The future water material is missing.')
    mdl_target=project/'assets'/MDL
    if not mdl_target.parent.is_dir(): raise RuntimeError('Present assets folder not found.')
    if mdl_target.exists() and mdl_target.read_bytes()!=mdl_source.read_bytes():
        raise RuntimeError('A different water MDL already exists in the present assets folder.')
    if not mdl_target.exists(): shutil.copy2(mdl_source,mdl_target)
    pavement_paths=['/World/Present_Foundation/Promenade_Base','/World/Present_Foundation/Textured_Sidewalk']
    to_hide=[p for p in [stage.GetPrimAtPath(x) for x in pavement_paths] if p]
    previous=[(p,UsdGeom.Imageable(p).GetVisibilityAttr().Get()) for p in to_hide+[original]]
    try:
        UsdGeom.Xform.Define(stage,NEW_GROUP)
        if not Sdf.CopySpec(source_layer,Sdf.Path(SOURCE_MATERIAL),root,Sdf.Path(NEW_MATERIAL)):
            raise RuntimeError('Could not copy the future wave material.')
        shader=stage.GetPrimAtPath(NEW_MATERIAL+'/Shader')
        if not shader: raise RuntimeError('Copied water shader was not found.')
        shader.GetAttribute('info:mdl:sourceAsset').Set(Sdf.AssetPath('./assets/'+MDL))
        if not Sdf.CopySpec(root,Sdf.Path('/World/Water'),root,Sdf.Path(NEW_WATER)):
            raise RuntimeError('Could not duplicate the water surface.')
        water=stage.GetPrimAtPath(NEW_WATER)
        move=water.GetAttribute('xformOp:translate')
        for time in move.GetTimeSamples(): move.ClearAtTime(time)
        move.Set(initial_position)
        UsdGeom.Imageable(water).MakeVisible()
        UsdShade.MaterialBindingAPI.Apply(water).Bind(UsdShade.Material(stage.GetPrimAtPath(NEW_MATERIAL)))
        for prim in to_hide: UsdGeom.Imageable(prim).MakeInvisible()
        UsdGeom.Imageable(original).MakeInvisible()
    except Exception:
        stage.RemovePrim(NEW_GROUP)
        for prim,value in previous:
            UsdGeom.Imageable(prim).GetVisibilityAttr().Set(value or UsdGeom.Tokens.inherited)
        raise
    print('Pavement hidden. Future wave material applied to present water.')
    print('Present water height is fixed at its original frame-zero level; wave material retains its future animation.')
    print('Original water and pavement are still in the stage, hidden. Review, then save the scene manually.')

if __name__ == '__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
