"""Preview a rust casual jacket on the second male walker; never saves the stage.

The garment subset was checked against the actual male texture atlas and a
rendered walking pose. It does not include the face or hands. The old original
black outfit remains available on the first male walker.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

PERSON=Sdf.Path('/Waterfront_Pedestrian_Preview/Person_03_male')
ACTOR=PERSON.AppendChild('Character')
MARK='userProperties:rustJacketPreview20261123'

def _jacket_uv(v):
    x,y=float(v[0]),1-float(v[1])
    return ((.03<x<.53 and .68<y<.97) or
            (.57<x<.73 and .40<y<.98) or
            (.89<x<.985 and .37<y<.65))

def _mask(mesh):
    geo=UsdGeom.Mesh(mesh); counts=geo.GetFaceVertexCountsAttr().Get()
    uv=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st0')
    if not uv or uv.GetInterpolation()!='faceVarying' or not uv.IsIndexed():
        raise RuntimeError('The checked jacket texture coordinates are missing.')
    values,indices=uv.Get(),uv.GetIndices()
    if len(counts)!=14490 or len(values)!=8520 or len(indices)!=43470 or sum(counts)!=len(indices):
        raise RuntimeError('The checked casual man mesh has changed.')
    selected=[]; offset=0
    for face,n in enumerate(counts):
        if all(_jacket_uv(values[indices[offset+j]]) for j in range(n)): selected.append(face)
        offset+=n
    if len(selected)!=2960: raise RuntimeError('The checked jacket mapping differs; no outfit was changed.')
    return selected

def preflight(stage,viewport):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    person=stage.GetPrimAtPath(PERSON); actor=stage.GetPrimAtPath(ACTOR)
    if not person or not actor or person.GetAttribute(MARK):
        raise RuntimeError('The casual male walker is missing or already recolored.')
    if UsdGeom.Imageable(actor).ComputeVisibility(Usd.TimeCode(0))==UsdGeom.Tokens.invisible:
        raise RuntimeError('The casual male walker is hidden. First apply the previous waterfront preview that replaces the blue worker, then run this preview.')
    meshes=[p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh)]
    if len(meshes)!=1: raise RuntimeError('Unexpected casual male mesh layout.')
    mesh=meshes[0]; faces=_mask(mesh)
    mat=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
    if not mat or not str(mat.GetPath()).startswith(str(ACTOR)+'/'):
        raise RuntimeError('The casual male material is unavailable.')
    shader=stage.GetPrimAtPath(mat.GetPath().AppendChild('Shader'))
    if not shader or not shader.GetAttribute('inputs:diffuse_color_constant') or not shader.GetAttribute('inputs:diffuse_texture_strength'):
        raise RuntimeError('The expected clothing shader is missing.')
    if stage.GetPrimAtPath(ACTOR.AppendChild('DistinctCasualWardrobe')):
        raise RuntimeError('A casual wardrobe is already present.')
    subsets=UsdGeom.Subset.GetAllGeomSubsets(UsdGeom.Imageable(mesh))
    if any(s.GetFamilyNameAttr().Get()=='materialBind' for s in subsets):
        raise RuntimeError('This mesh already contains clothing assignments.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'person':person,'actor':actor,'mesh':mesh,'material':mat,'faces':faces}

def apply(stage,p):
    if stage!=p['stage'] or p['person'].GetAttribute(MARK):raise RuntimeError('Scene changed after the outfit check.')
    try:
        scope=ACTOR.AppendChild('DistinctCasualWardrobe');UsdGeom.Scope.Define(stage,scope)
        mat=UsdShade.Material.Define(stage,scope.AppendChild('RustJacket'))
        if not mat.GetPrim().GetReferences().AddInternalReference(p['material'].GetPath()):
            raise RuntimeError('Could not copy the existing garment material.')
        shader=stage.GetPrimAtPath(mat.GetPath().AppendChild('Shader'))
        if not shader or not shader.GetAttribute('inputs:diffuse_color_constant').Set(Gf.Vec3f(.55,.16,.065)) or not shader.GetAttribute('inputs:diffuse_texture_strength').Set(.18):
            raise RuntimeError('Could not color the casual jacket.')
        subset=UsdShade.MaterialBindingAPI(p['mesh']).CreateMaterialBindSubset('DistinctCasualJacket',Vt.IntArray(p['faces']))
        if not subset or not UsdShade.MaterialBindingAPI.Apply(subset.GetPrim()).Bind(mat):
            raise RuntimeError('Could not apply the jacket-only material.')
        actual=UsdShade.MaterialBindingAPI(subset.GetPrim()).ComputeBoundMaterial()[0]
        if not actual or actual.GetPath()!=mat.GetPath() or list(subset.GetIndicesAttr().Get())!=p['faces']:
            raise RuntimeError('The jacket material did not bind correctly.')
        original=UsdShade.MaterialBindingAPI(p['mesh']).ComputeBoundMaterial()[0]
        if not original or original.GetPath()!=p['material'].GetPath():
            raise RuntimeError('The skin and the original clothing material changed.')
        if not p['person'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not mark the wardrobe preview.')
    except Exception:
        if not p['root'].ImportFromString(p['before']) or p['root'].ExportToString()!=p['before']:
            raise RuntimeError('Restoration failed; do not save the scene.')
        raise

def rollback(stage,p):
    if not p['root'].ImportFromString(p['before']) or p['root'].ExportToString()!=p['before']:
        raise RuntimeError('Restoration failed; do not save the scene.')
