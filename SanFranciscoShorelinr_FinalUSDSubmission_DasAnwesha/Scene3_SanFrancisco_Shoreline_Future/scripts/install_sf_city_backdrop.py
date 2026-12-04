"""Add a separate illustrative San Francisco city backdrop.

Use the intended final perspective camera before running. The placement is a
starting estimate, not geographic registration. No existing geometry changes.
"""
import math
from pathlib import Path
import omni.usd
from omni.kit.viewport.utility import get_active_viewport
from pxr import Gf, Usd, UsdGeom

ASSET=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\San_Francisco_California_USA.usdz')
PATH='/SanFrancisco_City_Backdrop'
SCALE=3.0
stage=omni.usd.get_context().get_stage()
if not stage or not ASSET.is_file(): raise RuntimeError('Open the scene and check that the city asset exists; no changes made.')
if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer() or not stage.GetRootLayer().permissionToEdit: raise RuntimeError('The root layer must be editable; no changes made.')
if stage.GetPrimAtPath(PATH): raise RuntimeError('The city backdrop already exists; no changes made.')
if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimeter stage; no changes made.')
bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
water=stage.GetPrimAtPath('/World/Water')
if not bridge or not water or not bridge.IsLoaded(): raise RuntimeError('Load the bridge and water first; no changes made.')
viewport=get_active_viewport()
camera=stage.GetPrimAtPath(str(viewport.camera_path)) if viewport else None
if not camera or not camera.IsA(UsdGeom.Camera): raise RuntimeError('Active camera unavailable; no changes made.')
source=Usd.Stage.Open(str(ASSET))
if not source or not source.GetDefaultPrim() or UsdGeom.GetStageUpAxis(source)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(source)-.01)>1e-8: raise RuntimeError('City asset is unavailable or has unexpected units; no changes made.')
purposes=[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]
cache=UsdGeom.BBoxCache(Usd.TimeCode(0),purposes)
bridge_box=cache.ComputeWorldBound(bridge).ComputeAlignedRange()
water_box=cache.ComputeWorldBound(water).ComputeAlignedRange()
source_box=UsdGeom.BBoxCache(Usd.TimeCode.Default(),purposes).ComputeWorldBound(source.GetDefaultPrim()).ComputeAlignedRange()
if bridge_box.IsEmpty() or water_box.IsEmpty() or source_box.IsEmpty(): raise RuntimeError('Cannot measure the bridge, water, or city; no changes made.')
matrix=UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(camera)
eye=matrix.Transform(Gf.Vec3d(0,0,0)); forward=matrix.TransformDir(Gf.Vec3d(0,0,-1))
forward[1]=0
if forward.GetLength()<1e-6: raise RuntimeError('Camera direction is vertical; no changes made.')
forward.Normalize()
right=matrix.TransformDir(Gf.Vec3d(1,0,0)); right[1]=0
if right.GetLength()<1e-6: raise RuntimeError('Cannot determine camera right; no changes made.')
right.Normalize()
if abs(Gf.Dot(right,forward))>0.05: raise RuntimeError('Unexpected camera roll; no changes made.')
corners=[Gf.Vec3d(x,y,z) for x in (bridge_box.GetMin()[0],bridge_box.GetMax()[0]) for y in (bridge_box.GetMin()[1],bridge_box.GetMax()[1]) for z in (bridge_box.GetMin()[2],bridge_box.GetMax()[2])]
bridge_far=max(Gf.Dot(c-eye,forward) for c in corners)
if bridge_far<=0: raise RuntimeError('Bridge is behind the active camera; no changes made.')
size=source_box.GetSize(); center=source_box.GetMidpoint()
radius=math.hypot(size[0],size[2])*SCALE/2
depth=bridge_far+radius+3000.0
side_offset=size[0]*SCALE*.18
position=eye + forward*depth + right*side_offset
position[1]=water_box.GetMax()[1]
angle=math.degrees(math.atan2(-right[2],right[0]))
try:
    with Usd.EditContext(stage,stage.GetRootLayer()):
        root=UsdGeom.Xform.Define(stage,PATH)
        root.AddTranslateOp().Set(position)
        root.AddRotateYOp().Set(angle)
        root.AddScaleOp().Set(Gf.Vec3f(SCALE,SCALE,SCALE))
        root.AddTranslateOp(opSuffix='cityCenter').Set(Gf.Vec3d(-center[0],-source_box.GetMin()[1],-center[2]))
        city=UsdGeom.Xform.Define(stage,PATH+'/CityAsset')
        if not city.GetPrim().GetReferences().AddReference(str(ASSET).replace('\\','/')): raise RuntimeError('Cannot reference city asset.')
        if not stage.GetPrimAtPath(PATH+'/CityAsset/Meshes'): raise RuntimeError('City content did not compose.')
    actual=UsdGeom.BBoxCache(Usd.TimeCode(0),purposes).ComputeWorldBound(stage.GetPrimAtPath(PATH)).ComputeAlignedRange()
    if actual.IsEmpty(): raise RuntimeError('City bounds unavailable after adding the model.')
    citycorners=[Gf.Vec3d(x,y,z) for x in (actual.GetMin()[0],actual.GetMax()[0]) for y in (actual.GetMin()[1],actual.GetMax()[1]) for z in (actual.GetMin()[2],actual.GetMax()[2])]
    if min(Gf.Dot(c-eye,forward) for c in citycorners) <= bridge_far:
        raise RuntimeError('City depth does not clear the bridge; backdrop removed.')
except Exception:
    with Usd.EditContext(stage,stage.GetRootLayer()): stage.RemovePrim(PATH)
    raise
omni.usd.get_context().get_selection().set_selected_prim_paths([PATH],True)
print('City backdrop added behind the bridge at',PATH)
print('This is an illustrative arrangement, not georeferenced terrain.')
print('Inspect the active camera view and adjust position/scale if necessary. The stage is not saved.')
