import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade,UsdUtils,Sdf
import pedestrian_outfit_variety as v
s=Usd.Stage.CreateInMemory();p=UsdGeom.Xform.Define(s,'/Person/Character').GetPrim();asset=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Uniform_F_0001\uniform_f_0001.usd';p.GetReferences().AddReference(asset)
path=v.apply(s,p)
print('PASS',path)
for mesh in (q for q in Usd.PrimRange(p) if q.IsA(UsdGeom.Mesh)):
 if mesh.GetName() in ('Safety_vest','Cargo_pant','Baseball_Cap_0__0_','CC_Game_Body'):
  mat=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
  print(mesh.GetName(),mat.GetPath())
  shader=s.GetPrimAtPath(mat.GetPath().AppendChild('Shader'))
  if shader:
   for an in ('info:mdl:sourceAsset','inputs:diffuse_texture'):
    value=shader.GetAttribute(an).Get();print(an,value,'resolved',value.resolvedPath)
