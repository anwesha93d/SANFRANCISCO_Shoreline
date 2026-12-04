from pxr import Usd,UsdGeom,UsdSkel
f=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\SanFrancisco_Past.usd';s=Usd.Stage.Open(f)
for root in ['/Past_Cinematic_Swans_20261129','/Past_Wildlife_And_Fog_20261129','/Past_White_Flow_Fog_20261129','/Environment/DistantLight']:
 p=s.GetPrimAtPath(root);print('PRIM',root,bool(p))
 if not p:continue
 for x in p.GetChildren():
  if any(k in x.GetName() for k in ('Swan','Gull','Bank_')):
   cache=UsdGeom.BBoxCache(0,['default','render','proxy']);print('  ',x.GetPath(),'BOUND',cache.ComputeWorldBound(x).ComputeAlignedRange(),'visible',UsdGeom.Imageable(x).ComputeVisibility() if x.IsA(UsdGeom.Imageable) else '-', 'ops',[(o.GetOpName(),o.GetAttr().Get(0),o.GetAttr().GetTimeSamples()[:3]) for o in UsdGeom.Xformable(x).GetOrderedXformOps()] if x.IsA(UsdGeom.Xformable) else '')
for p in s.GetPrimAtPath('/World').GetChildren():
 if 'mountain' in p.GetName().lower():
  b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange();print('MT',p.GetName(),b)
for name in ('WaterSwan','WalkingSwan'):
 path='/Past_Cinematic_Swans_20261129/'+name;p=s.GetPrimAtPath(path)
 if p:
  for x in Usd.PrimRange(p):
   if x.IsA(UsdSkel.Animation):
    print('ANIM',x.GetPath(),'range',x.GetAttribute('rotations').GetTimeSamples()[:3],x.GetAttribute('rotations').GetTimeSamples()[-3:])
