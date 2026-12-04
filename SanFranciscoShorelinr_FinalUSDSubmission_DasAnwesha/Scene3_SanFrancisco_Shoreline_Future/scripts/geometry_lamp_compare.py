import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone);s.SetEditTarget(s.GetSessionLayer())
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models');ref.Load()
paths=['/World/__TierPathLight'+i for i in ('','_01','_02','_03')]
for path in paths:
 p=s.GetPrimAtPath(path);p.GetPayloads().SetPayloads([Sdf.Payload(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\geometry_3-TierPathLight.usd')]);p.Load()
 print('\n',path,'children',[str(c.GetPath()) for c in p.GetChildren()])
 for t in (0,382,483,700):
  cache=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]);pave=s.GetPrimAtPath('/World/Waterfront_Reference_Models/Overlook_stone_paving'); body=s.GetPrimAtPath(path+'/Body')
  a=cache.ComputeWorldBound(pave).ComputeAlignedRange();b=cache.ComputeWorldBound(body).ComputeAlignedRange();print(t,'pave top',round(a.GetMax()[1],3),'body bottom top',round(b.GetMin()[1],3),round(b.GetMax()[1],3),'offset',round(a.GetMax()[1]-b.GetMin()[1],3))
