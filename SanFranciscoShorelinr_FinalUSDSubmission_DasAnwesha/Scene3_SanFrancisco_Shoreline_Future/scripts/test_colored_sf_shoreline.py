import sys,types
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
stage=Usd.Stage.CreateInMemory();UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01)
root=UsdGeom.Xform.Define(stage,'/SanFrancisco_City_Backdrop');old=UsdGeom.Xform.Define(stage,'/SanFrancisco_City_Backdrop/CityAsset')
old.GetPrim().GetReferences().AddReference(r'C:/Users/anwes/OneDrive/Desktop/SanFranciscoShoreline/Scene3_SanFrancisco_Shoreline_Future/assets/San_Francisco_California_USA.usdz')
ctx=types.SimpleNamespace(get_stage=lambda:stage)
omni=types.ModuleType('omni');usdm=types.ModuleType('omni.usd');usdm.get_context=lambda:ctx;omni.usd=usdm;sys.modules['omni']=omni;sys.modules['omni.usd']=usdm
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\install_colored_sf_shoreline.py'
exec(compile(open(p,encoding='utf8').read(),p,'exec'),{'__name__':'__main__'})
assert UsdGeom.Imageable(old).ComputeVisibility() == UsdGeom.Tokens.invisible
assert stage.GetPrimAtPath('/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand')
print('PASS: colored footprint city composed; white city hidden; concept ground exists.')
