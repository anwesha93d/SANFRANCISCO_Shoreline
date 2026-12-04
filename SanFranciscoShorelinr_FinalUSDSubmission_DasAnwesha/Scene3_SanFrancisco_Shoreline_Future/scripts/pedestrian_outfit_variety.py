"""Give one uniform character a different outfit without tinting skin.

The variation is local to the referenced actor; source assets are untouched.
Use only with the distinct Uniform_F_0001 actor, after it has been referenced.
"""
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

def apply(stage, actor):
    if not actor or not actor.IsValid():
        raise RuntimeError('The uniform character is missing.')
    meshes=[p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh)]
    def unique(name):
        found=[p for p in meshes if p.GetName()==name]
        if len(found)!=1:raise RuntimeError('Expected one garment mesh: '+name)
        return found[0]
    vest=unique('Safety_vest');pants=unique('Cargo_pant');cap=unique('Baseball_Cap_0__0_')
    skin=unique('CC_Game_Body')
    oldskin=UsdShade.MaterialBindingAPI(skin).ComputeBoundMaterial()[0]
    basemat=UsdShade.MaterialBindingAPI(vest).ComputeBoundMaterial()[0]
    if not basemat or not oldskin:raise RuntimeError('Character material is not available.')
    original=basemat.GetPath(); root=actor.GetPath().AppendChild('WardrobeVariation')
    if stage.GetPrimAtPath(root):raise RuntimeError('Outfit variation already exists.')
    UsdGeom.Scope.Define(stage,root)
    def colored(name,color,strength):
        path=root.AppendChild(name)
        mat=UsdShade.Material.Define(stage,path)
        if not mat.GetPrim().GetReferences().AddInternalReference(original):
            raise RuntimeError('Cannot copy the garment material.')
        shader=stage.GetPrimAtPath(path.AppendChild('Shader'))
        if not shader:raise RuntimeError('Original garment shader is unavailable.')
        tint=shader.GetAttribute('inputs:diffuse_color_constant')
        blend=shader.GetAttribute('inputs:diffuse_texture_strength')
        if not tint or not blend or not tint.Set(Gf.Vec3f(*color)) or not blend.Set(strength):
            raise RuntimeError('Cannot change the garment color.')
        return mat
    blue=colored('BlueVestAndCap',(.07,.44,.68),.18)
    gray=colored('SlateTrousers',(.28,.33,.40),.30)
    for garment,mat in ((vest,blue),(cap,blue),(pants,gray)):
        binding=UsdShade.MaterialBindingAPI.Apply(garment)
        if not binding.Bind(mat):raise RuntimeError('Cannot bind changed garment.')
        effective,_=binding.ComputeBoundMaterial()
        if not effective or effective.GetPath()!=mat.GetPath():raise RuntimeError('Garment tint is not effective.')
    newskin=UsdShade.MaterialBindingAPI(skin).ComputeBoundMaterial()[0]
    if not newskin or newskin.GetPath()!=oldskin.GetPath():
        raise RuntimeError('Unexpected change to character skin.')
    return root
