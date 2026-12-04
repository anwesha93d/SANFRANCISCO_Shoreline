import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
stage.SetEditTarget(stage.GetSessionLayer())
local=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\lamp_TierPathLight_source.usd'.replace('\\','/')
for x in ('','_01','_02','_03'):
 p=stage.GetPrimAtPath('/World/__TierPathLight'+x)
 p.GetPayloads().SetPayloads([Sdf.Payload(local)])
for frame in (0,382,483,700):
 print('FRAME',frame)
 c=UsdGeom.BBoxCache(Usd.TimeCode(frame),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
 paving=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving')
 ref=c.ComputeWorldBound(paving).ComputeAlignedRange().GetMax()[1]
 print('paving top',round(ref,3))
 for x in ('','_01','_02','_03'):
  p=stage.GetPrimAtPath('/World/__TierPathLight'+x)
  box=c.ComputeWorldBound(p).ComputeAlignedRange()
  print(x or 'base','bottom',round(box.GetMin()[1],3),'top',round(box.GetMax()[1],3),'above paving',round(box.GetMin()[1]-ref,3))
