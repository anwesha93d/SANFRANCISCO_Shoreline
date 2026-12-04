import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
import future_research_lab_open_scene_20261126 as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Water','/World/Waterfront_Reference_Models','/Separate_Scientist_Podium_20261126'):s.Load(p)
if not s.GetPrimAtPath(m.LAB):m.apply(s)
for path in ('/Separate_Scientist_Podium_20261126/ResearchStation','/Separate_Scientist_Podium_20261126/Deck','/World/Waterfront_Reference_Models/MOVING_overlook_deck'):
 root=s.GetPrimAtPath(path)
 for p in Usd.PrimRange(root):
  if p.GetPath().pathElementCount>root.GetPath().pathElementCount+2:continue
  try:
   b=UsdGeom.BBoxCache(0,['default','proxy','render']).ComputeWorldBound(p).ComputeAlignedRange()
   print('INFO',p.GetPath(),p.GetTypeName(),tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()),flush=True)
  except Exception:pass
print('DONE',flush=True)
root=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
for p in Usd.PrimRange(root):
 if p.GetPath().pathElementCount>root.GetPath().pathElementCount+3 or not p.IsA(UsdGeom.Gprim):continue
 try:
  b=UsdGeom.BBoxCache(0,['default','proxy','render']).ComputeWorldBound(p).ComputeAlignedRange();lo,hi=b.GetMin(),b.GetMax()
  if lo[0]<450 and hi[0]>150 and lo[2]<3150 and hi[2]>2750 and hi[1]>160:print('NEAR',p.GetPath(),tuple(round(x,1) for x in lo),tuple(round(x,1) for x in hi),flush=True)
 except Exception:pass
for path in ('/World/Waterfront_Reference_Models/Overlook_end_rail','/World/Waterfront_Reference_Models/Overlook_end_rail_001','/World/Waterfront_Reference_Models/Overlook_end_rail_002','/World/Waterfront_Reference_Models/Overlook_end_post_001'):
 p=s.GetPrimAtPath(path);print('RAILOPS',path,[(str(o.GetOpName()),str(o.Get())) for o in UsdGeom.Xformable(p).GetOrderedXformOps()],flush=True)
