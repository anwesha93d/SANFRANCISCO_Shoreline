import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
project=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
person=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
for name,path in [('project',project),('person',person)]:
 s=Usd.Stage.Open(path,load=Usd.Stage.LoadNone); print('\n',name,'up',UsdGeom.GetStageUpAxis(s),'meters/unit',UsdGeom.GetStageMetersPerUnit(s),'TCPS',s.GetTimeCodesPerSecond(),'default',s.GetDefaultPrim().GetPath())
 cache=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
 if name=='project':
  s.Load('/World/Waterfront_Reference_Models')
  for p in s.GetPrimAtPath('/World/Waterfront_Reference_Models').GetChildren():
   if any(k in p.GetName().lower() for k in ('walkway','gangway','shore','promenade','ground','landing','ramp')) and not any(k in p.GetName().lower() for k in ('rail','post','joint')):
    b=cache.ComputeWorldBound(p).ComputeAlignedRange();print('FIXED',p.GetName(),b.GetMin(),b.GetMax())
  for prim in s.GetPseudoRoot().GetChildren(): print('ROOT',prim.GetPath())
  for p in s.GetPrimAtPath('/World').GetChildren():
   n=p.GetName().lower()
   if any(k in n for k in ('walk','promenade','waterfront_reference','lamp','light')):
    b=cache.ComputeWorldBound(p).ComputeAlignedRange()
    print('BOUNDS',p.GetPath(), b.GetMin(),b.GetMax())
 else:
  b=cache.ComputeWorldBound(s.GetDefaultPrim()).ComputeAlignedRange();print('BOUNDS person',b.GetMin(),b.GetMax())
  for p in s.Traverse():
   if p.GetTypeName()=='Skeleton': print('SKEL',p.GetPath(),p.GetRelationship('skel:animationSource').GetTargets())
   if p.GetTypeName()=='Mesh':
    b=cache.ComputeWorldBound(p).ComputeAlignedRange();print('MESH',p.GetPath(),b.GetMin(),b.GetMax())
