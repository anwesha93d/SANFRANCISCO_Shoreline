"""Read-only inspection of the visitors, their shoes, and nearby deck surfaces."""
import json,math
import omni.usd,omni.timeline
from pxr import Usd,UsdGeom,UsdSkel,Gf
s=omni.usd.get_context().get_stage();timeline=omni.timeline.get_timeline_interface();t=timeline.get_current_time()*s.GetTimeCodesPerSecond();tc=Usd.TimeCode(t)
xc=UsdGeom.XformCache(tc);bc=UsdGeom.BBoxCache(tc,['default','render','proxy'],useExtentsHint=False);report={'frame':t,'people':{}}
for name in ('Male','Female'):
 person=s.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+name);model=s.GetPrimAtPath(person.GetPath().AppendPath('DistinctVisitor/Model'))
 roots=[p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Root)]; assert len(roots)==1
 skel=next(p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdSkel.Skeleton));cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));body=[];shoe=[]
 for p in Usd.PrimRange(roots[0]):
  if not p.IsA(UsdGeom.Mesh) or UsdGeom.Imageable(p).ComputeVisibility(tc)==UsdGeom.Tokens.invisible:continue
  geo=UsdGeom.Mesh(p);src=geo.GetPointsAttr().Get();points=type(src)(src);query=cache.GetSkinningQuery(p);assert query.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(tc),points,tc);mat=xc.GetLocalToWorldTransform(p);verts=[mat.Transform(x) for x in points]
  low=min(x[1] for x in verts);high=max(x[1] for x in verts)
  body.append({'path':str(p.GetPath()),'bottom':low,'top':high,'count':len(verts)})
  if '/Shoes/' in str(p.GetPath()):shoe=verts
 assert shoe
 x=sum(p[0] for p in shoe)/len(shoe);z=sum(p[2] for p in shoe)/len(shoe);lowest=min(p[1] for p in shoe)
 surfaces=[];root=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
 for p in Usd.PrimRange(root):
  if not (p.IsA(UsdGeom.Mesh) or p.IsA(UsdGeom.Cube)):continue
  if UsdGeom.Imageable(p).ComputeVisibility(tc)==UsdGeom.Tokens.invisible:continue
  b=bc.ComputeWorldBound(p).ComputeAlignedRange()
  if b.IsEmpty():continue
  a,b2=b.GetMin(),b.GetMax()
  if a[0]-10<=x<=b2[0]+10 and a[2]-10<=z<=b2[2]+10 and lowest-30<=b2[1]<=lowest+30:
   surfaces.append({'path':str(p.GetPath()),'minY':a[1],'maxY':b2[1]})
 report['people'][name]={'shoeCenter':[x,z],'meshes':body,'surfaces':sorted(surfaces,key=lambda a:a['maxY'],reverse=True)}
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\live_visitor_footing_report_20261126.json'
with open(path,'w',encoding='utf-8') as f:json.dump(report,f,indent=2)
print('Footing diagnosis written:',path)
