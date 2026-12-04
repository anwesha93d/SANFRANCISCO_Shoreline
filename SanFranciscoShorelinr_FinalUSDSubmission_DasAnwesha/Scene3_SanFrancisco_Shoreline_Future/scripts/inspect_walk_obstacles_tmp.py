exec(open('inspect_routes_tmp.py',encoding='utf8').read().split('for x in ref.GetChildren():')[0])
for x in ref.GetChildren():
 n=x.GetName()
 if any(term in n.lower() for term in ('bench','planter','pav','tile','overlook_deck')):
  b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(x).ComputeAlignedRange()
  if not b.IsEmpty():
   print(n,tuple(round(v,2) for v in b.GetMin()),tuple(round(v,2) for v in b.GetMax()))
