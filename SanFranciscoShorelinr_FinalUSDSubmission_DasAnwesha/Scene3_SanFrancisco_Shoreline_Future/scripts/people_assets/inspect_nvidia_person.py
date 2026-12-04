import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, Sdf, UsdSkel, UsdUtils
import pathlib
root=pathlib.Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001')
for fname in ('party-m-0001.usd','Motion/mobile_stand_m.usd'):
 p=root / fname
 layer=Sdf.Layer.FindOrOpen(str(p)); print('\nLAYER',p, 'EXTERNAL',layer.GetExternalReferences())
 stage=Usd.Stage.Open(str(p)); print('STAGE',bool(stage),'ROOT',stage.GetDefaultPrim(),'TCPS',stage.GetTimeCodesPerSecond(),'RANGE',stage.GetStartTimeCode(),stage.GetEndTimeCode())
 layers, assets, unresolved = UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(p)))
 print('DEPENDENCIES layers:',len(layers),'assets:',len(assets),'unresolved:',unresolved)
 for asset in assets: print('ASSET',asset)
 for prim in stage.Traverse():
  if prim.GetTypeName() in ('SkelRoot','Skeleton','SkelAnimation'):
   print('PRIM',prim.GetPath(),prim.GetTypeName())
   for a in prim.GetAttributes():
    t=a.GetTimeSamples()
    if t: print('TIME SAMPLES',a.GetName(),len(t),t[0],t[-1])
   for rel in prim.GetRelationships():
    if rel.GetTargets(): print('REL',rel.GetName(),rel.GetTargets())
