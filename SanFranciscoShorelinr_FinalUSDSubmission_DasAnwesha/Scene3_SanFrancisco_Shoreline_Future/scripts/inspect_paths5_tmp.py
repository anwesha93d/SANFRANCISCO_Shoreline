exec(open('inspect_routes_tmp.py',encoding='utf8').read().split('for x in ref.GetChildren():')[0])
for x in ref.GetChildren():
 n=x.GetName()
 if any(q in n.lower() for q in ('bench','planter','light','guardrail','post','rail')):
  b=UsdGeom.BBoxCache(0,['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(x).ComputeAlignedRange()
  if not b.IsEmpty() and b.GetMax()[1]>=152 and b.GetMin()[1]<=330:
   lo,hi=b.GetMin(),b.GetMax()
   print(n,tuple(round(q,1) for q in lo),tuple(round(q,1) for q in hi))
