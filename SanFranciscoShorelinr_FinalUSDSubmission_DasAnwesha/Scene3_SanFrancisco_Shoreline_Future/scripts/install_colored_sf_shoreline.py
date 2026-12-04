"""Replace the white city backdrop visually with a colored SF concept.

The new city uses real footprint/height data but approximate materials and an
artistic, non-georeferenced placement. Original city is hidden, not deleted.
No water, bridge, camera or other scene content is changed; no stage is saved.
"""
import math
from pathlib import Path
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

ASSET = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\San_Francisco_Colored_Footprints\San_Francisco_Downtown_Colored.usda')
ROOT_PATH = Sdf.Path('/SanFrancisco_City_Backdrop')
OLD_PATH = ROOT_PATH.AppendChild('CityAsset')
NEW_PATH = ROOT_PATH.AppendChild('ColoredWaterfront')
stage = omni.usd.get_context().get_stage()
if not stage or not ASSET.is_file():
    raise RuntimeError('Open the waterfront scene and check the colored city asset; no changes made.')
layer = stage.GetRootLayer()
if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
    raise RuntimeError('The root layer must be the editable target; no changes made.')
if UsdGeom.GetStageUpAxis(stage) != UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
    raise RuntimeError('Expected a Y-up, centimeter stage; no changes made.')
backdrop=stage.GetPrimAtPath(ROOT_PATH)
old=stage.GetPrimAtPath(OLD_PATH)
if not backdrop or not old or not old.IsLoaded():
    raise RuntimeError('Existing white city backdrop is missing or unloaded; no changes made.')
if stage.GetPrimAtPath(NEW_PATH):
    raise RuntimeError('The colored waterfront is already installed; no changes made.')
source=Usd.Stage.Open(str(ASSET))
if not source or not source.GetDefaultPrim() or UsdGeom.GetStageUpAxis(source)!=UsdGeom.Tokens.z or abs(UsdGeom.GetStageMetersPerUnit(source)-1.0)>1e-8:
    raise RuntimeError('Unexpected colored city asset or source units; no changes made.')
purposes=[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]
src_box=UsdGeom.BBoxCache(Usd.TimeCode.Default(),purposes,useExtentsHint=False).ComputeWorldBound(source.GetDefaultPrim()).ComputeAlignedRange()
old_box=UsdGeom.BBoxCache(Usd.TimeCode(0),purposes,useExtentsHint=False).ComputeRelativeBound(old,backdrop).ComputeAlignedRange()
if src_box.IsEmpty() or old_box.IsEmpty():
    raise RuntimeError('Cannot measure city assets; no changes made.')
src_lo,src_hi=src_box.GetMin(),src_box.GetMax()
old_lo,old_hi=old_box.GetMin(),old_box.GetMax()
src_size,old_size=src_box.GetSize(),old_box.GetSize()
if min(src_size[0],src_size[1],src_size[2],old_size[0],old_size[2])<=0:
    raise RuntimeError('Unexpected empty city dimensions; no changes made.')
# Target centimeters per source meter, deliberately compressed for an
# illustrative camera backdrop; X/Y footprint proportions are preserved.
scale=min(old_size[0]/src_size[0],old_size[2]/src_size[1])
if not 0.05 <= scale <= 10.0:
    raise RuntimeError('Unexpected skyline placement scale; no changes made.')
target_x=(old_lo[0]+old_hi[0])/2 + old_size[0]*.12
target_z=(old_lo[2]+old_hi[2])/2
target_y=old_lo[1]+0.5
src_center_x=(src_lo[0]+src_hi[0])/2
src_center_y=(src_lo[1]+src_hi[1])/2
old_vis=UsdGeom.Imageable(old).GetVisibilityAttr()
old_attr_path=OLD_PATH.AppendProperty('visibility')
old_spec=layer.GetAttributeAtPath(old_attr_path)
had_old_spec=bool(old_spec)
had_default=old_spec.HasInfo('default') if old_spec else False
old_default=old_spec.GetInfo('default') if had_default else None
try:
    UsdGeom.Xform.Define(stage,NEW_PATH)
    place=UsdGeom.Xform.Define(stage,NEW_PATH.AppendChild('CityPlacement'))
    place.AddTranslateOp().Set(Gf.Vec3d(target_x,target_y,target_z))
    place.AddRotateXOp().Set(-90.0)
    place.AddScaleOp().Set(Gf.Vec3f(scale,scale,scale))
    place.AddTranslateOp(opSuffix='sourceCenter').Set(Gf.Vec3d(-src_center_x,-src_center_y,-src_lo[2]))
    city=UsdGeom.Xform.Define(stage,place.GetPath().AppendChild('City'))
    if not city.GetPrim().GetReferences().AddReference(str(ASSET).replace('\\','/')):
        raise RuntimeError('Could not load colored city model.')
    if not any(p.IsA(UsdGeom.Mesh) for p in Usd.PrimRange(city.GetPrim())):
        raise RuntimeError('Colored city model has no meshes.')
    # A thin, irregular land surface sits under the city. It has no tall
    # vertical rectangular sides, and is illustrative rather than terrain.
    material=UsdShade.Material.Define(stage,NEW_PATH.AppendPath('Looks/Land'))
    shader=UsdShade.Shader.Define(stage,material.GetPath().AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.24,.28,.23))
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.92)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    half_x=src_size[0]*scale*.52
    half_z=src_size[1]*scale*.48
    border=[(-1,-.72),(-.78,-.88),(-.52,-.83),(-.23,-.96),(.05,-.90),(.3,-1),(.56,-.91),(.8,-.83),(1,-.62),(1,.72),(.68,.9),(.28,.92),(-.1,1),(-.48,.93),(-.82,.91),(-1,.70)]
    pts=[Gf.Vec3f(target_x,target_y-.15,target_z)] + [Gf.Vec3f(target_x+x*half_x,target_y-.15,target_z+z*half_z) for x,z in border]
    counts=[3]*len(border); indices=[]
    for i in range(len(border)): indices.extend([0,1+i,1+(i+1)%len(border)])
    ground=UsdGeom.Mesh.Define(stage,NEW_PATH.AppendChild('CoastalLand'))
    ground.CreatePointsAttr(Vt.Vec3fArray(pts)); ground.CreateFaceVertexCountsAttr(Vt.IntArray(counts)); ground.CreateFaceVertexIndicesAttr(Vt.IntArray(indices)); ground.CreateSubdivisionSchemeAttr('none'); ground.CreateDoubleSidedAttr(True)
    UsdShade.MaterialBindingAPI.Apply(ground.GetPrim()).Bind(material)
    if not old_vis.Set(UsdGeom.Tokens.invisible):
        raise RuntimeError('Cannot hide the old white city.')
    if UsdGeom.Imageable(old).ComputeVisibility(Usd.TimeCode(0))!=UsdGeom.Tokens.invisible:
        raise RuntimeError('A stronger layer prevents hiding the old white city.')
    result=UsdGeom.BBoxCache(Usd.TimeCode(0),purposes,useExtentsHint=False).ComputeRelativeBound(city.GetPrim(),backdrop).ComputeAlignedRange()
    if result.IsEmpty() or abs(result.GetMin()[1]-target_y)>0.1:
        raise RuntimeError('The colored skyline did not align to the shoreline.')
except Exception:
    stage.RemovePrim(NEW_PATH)
    spec=layer.GetAttributeAtPath(old_attr_path)
    if spec:
        if had_default: spec.SetInfo('default',old_default)
        elif not had_old_spec:
            owner=layer.GetPrimAtPath(OLD_PATH)
            if owner: owner.RemoveProperty(spec)
        elif spec.HasInfo('default'): spec.ClearInfo('default')
    print('Colored waterfront update failed; original city visibility restored.')
    raise
print('Colored SF footprint skyline and low coastal land added as',NEW_PATH)
print('Old white city is hidden, not deleted. Scene not saved.')
print('Footprints/heights are data-based, but colors, shoreline and placement are illustrative, not georegistered.')
print('Inspect the bridge, skyline, water and meter together at frames 0 and 700.')
