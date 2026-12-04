"""Add the first waterfront foundation to a COPY of SanFrancisco_Present.usd.

Run with the USD Python runtime distributed with Omniverse. The original
future scene is only read; the bridge payload resolves to this project's
assets directory. Geometry is arranged for the Present_Foundation_Camera.
"""
from pathlib import Path
import shutil
from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf

project = Path(__file__).resolve().parent.parent
scene = project / 'SanFrancisco_Present.usd'
future = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd')
backup = project / 'layers' / 'SanFrancisco_Present_before_foundation.usd'
if not scene.is_file() or not future.is_file(): raise FileNotFoundError('Present or future USD not found')
if not backup.exists(): shutil.copy2(scene,backup)
stage=Usd.Stage.Open(str(scene),load=Usd.Stage.LoadNone)
source=Usd.Stage.Open(str(future),load=Usd.Stage.LoadNone)
if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected Y-up centimetre stage')
if stage.GetPrimAtPath('/World/Present_Foundation'): raise RuntimeError('Foundation already exists; use the backup to restart')
root=stage.GetRootLayer(); src=source.GetRootLayer()
# Copy the authored geometry and transform from the existing future. The bridge
# payload uses ./assets/... so it resolves to the copy in this project folder.
for name in ('Water','Golden_Gate_Bridge_Connected'):
 path=Sdf.Path('/World/'+name)
 if stage.GetPrimAtPath(path): raise RuntimeError('Refusing to overwrite '+str(path))
 if not Sdf.CopySpec(src,path,root,path): raise RuntimeError('Failed to copy '+str(path))

# Match the world-space offset used by the future stage for both shared assets.
world=UsdGeom.Xformable(stage.GetPrimAtPath('/World'))
if world.GetOrderedXformOps(): raise RuntimeError('World already has transforms: align manually')
world.AddTranslateOp().Set(Gf.Vec3d(0,0,757.9301))

# A simple, clean water material remains portable if the future MDL is absent.
UsdGeom.Xform.Define(stage,'/World/Present_Foundation')
looks=UsdGeom.Scope.Define(stage,'/World/Present_Foundation/Looks')
def mat(name,color,roughness,metallic=0.0):
 m=UsdShade.Material.Define(stage,looks.GetPath().AppendChild(name)); sh=UsdShade.Shader.Define(stage,m.GetPath().AppendChild('Surface'))
 sh.CreateIdAttr('UsdPreviewSurface'); sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color)); sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(roughness); sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metallic)
 m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface'); return m
water=mat('BayWater',(.025,.20,.28),.20,.12); concrete=mat('Seawall',(.52,.48,.40),.85); deck=mat('PromenadeBase',(.66,.62,.53),.9)
UsdShade.MaterialBindingAPI.Apply(stage.GetPrimAtPath('/World/Water')).Bind(water)
def block(name,loc,dimensions,material):
 p=UsdGeom.Cube.Define(stage,'/World/Present_Foundation/'+name); p.CreateSizeAttr(1.0); p.AddTranslateOp().Set(Gf.Vec3d(*loc)); p.AddScaleOp().Set(Gf.Vec3f(*dimensions)); UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(material)
block('Seawall',(0,95,1750),(16000,250,100),concrete)
block('Promenade_Base',(0,235,1125),(16000,35,1150),deck)
ground=stage.GetPrimAtPath('/Environment/ground')
if ground: UsdGeom.Imageable(ground).MakeInvisible()
camera=UsdGeom.Camera.Define(stage,'/Present_Foundation_Camera')
eye=Gf.Vec3d(5000,400,1550+757.9301); target=Gf.Vec3d(-3000,220,2600+757.9301)
camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(eye,target,Gf.Vec3d(0,1,0)).GetInverse()); camera.CreateFocalLengthAttr(30); camera.CreateClippingRangeAttr(Gf.Vec2f(1,100000))
root.Save()
print('Saved',scene,'backup',backup)
