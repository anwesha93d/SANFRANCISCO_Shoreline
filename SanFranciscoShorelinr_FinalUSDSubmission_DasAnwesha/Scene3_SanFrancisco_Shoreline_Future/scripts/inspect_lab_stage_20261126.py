import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for path in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126','/SeaLevelDisplay_Installed'):s.Load(Sdf.Path(path))
paths=('/World/Water','/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001','/Separate_Scientist_Podium_20261126','/Separate_Scientist_Podium_20261126/Deck/Platform','/Separate_Scientist_Podium_20261126/Deck/Float_0','/Separate_Scientist_Podium_20261126/Deck/Float_1','/Separate_Scientist_Podium_20261126/ResearchStation','/Separate_Scientist_Podium_20261126/Researcher_Male','/Separate_Scientist_Podium_20261126/Researcher_Female','/Waterfront_Full_View_Camera_20261123')
for path in paths:
 p=s.GetPrimAtPath(path);print('PRIM',path,bool(p),flush=True)
 if not p:continue
 xf=UsdGeom.Xformable(p)
 if xf:
  print('OPS',[(o.GetName(),str(o.Get(0)),o.GetAttr().GetTimeSamples()[:3]) for o in xf.GetOrderedXformOps()],flush=True)
  print('WORLD',str(UsdGeom.XformCache(0).GetLocalToWorldTransform(p).ExtractTranslation()),flush=True)
 if p.IsA(UsdGeom.Imageable):
  b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  if not b.IsEmpty():print('BBOX',str(b.GetMin()),str(b.GetMax()),flush=True)
print('LAB_INSPECTION_COMPLETE',flush=True)
