import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path, Usd.Stage.LoadNone)
print('stage',s.GetRootLayer().identifier)
for path in ['/World/Waterfront_Reference_Models','/World/Waterfront_Corner_Attachment','/World/Waterfront_Corner_Attachment_01','/World/PushGraph/WaterCurveNode','/World/Water']:
 p=s.GetPrimAtPath(path)
 print('\nPRIM',path,'valid',bool(p))
 if not p: continue
 print('type',p.GetTypeName(),'active',p.IsActive(),'loaded',p.IsLoaded(),'payload',p.GetMetadata('payload'),'references',p.GetMetadata('references'))
 print('authored xform times',[(str(a.GetName()),a.GetTimeSamples(),str(a.Get())) for a in p.GetAttributes() if str(a.GetName()).startswith('xformOp:')])
 if 'WaterCurveNode' in path:
  print('ALL ATTRS',[(str(a.GetName()),str(a.Get()),[str(c) for c in a.GetConnections()]) for a in p.GetAttributes()])
  print('RELATIONS',[(str(r.GetName()),[str(t) for t in r.GetTargets()]) for r in p.GetRelationships()])
  graph=p.GetParent()
  print('GRAPH METADATA',graph.GetAllMetadata())
  print('GRAPH ATTRS',[(str(a.GetName()),str(a.Get()),[str(c) for c in a.GetConnections()]) for a in graph.GetAttributes()])
  for node in graph.GetChildren():
   print('NODE',node.GetPath(), 'active',node.IsActive(), 'attrs',[(str(a.GetName()),str(a.Get()),[str(c) for c in a.GetConnections()]) for a in node.GetAttributes()], 'rels',[(str(r.GetName()),[str(t) for t in r.GetTargets()]) for r in node.GetRelationships()])
 try:
  p.Load()
  cache=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
  b=cache.ComputeWorldBound(p).ComputeAlignedRange()
  print('bbox',b.GetMin(),b.GetMax())
  print('children',[(c.GetName(),c.GetTypeName()) for c in p.GetChildren()][:30])
 except Exception as e: print('error',repr(e))
 if path.endswith('Waterfront_Reference_Models'):
  for sub in ['MOVING_overlook_deck','FIXED_curved_promenade','SEPARATE_connection_deck']:
   c=s.GetPrimAtPath(path+'/'+sub)
   if c:
    b=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(c).ComputeAlignedRange()
    print('part',sub,'bbox',b.GetMin(),b.GetMax())
