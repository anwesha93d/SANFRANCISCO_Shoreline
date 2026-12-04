exec(open('temp_uniform_compat.py').read().split('for sex,dir')[0])
from pxr import UsdShade
s=Usd.Stage.Open(str(base/'Uniform_F_0001'/'uniform_f_0001.usd'))
for p in s.Traverse():
 if p.IsA(UsdGeom.Mesh):
  mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
  print('MESH',p.GetPath(),'MATERIAL',mat.GetPath() if mat else None)
  if mat:
   for child in mat.GetPrim().GetChildren():
    if child.IsA(UsdShade.Shader):
     for a in child.GetAttributes():
      if a.GetName().startswith('inputs:diffuse') or 'mdl:sourceAsset' in a.GetName(): print(' SHADER',a.GetName(),a.Get())
