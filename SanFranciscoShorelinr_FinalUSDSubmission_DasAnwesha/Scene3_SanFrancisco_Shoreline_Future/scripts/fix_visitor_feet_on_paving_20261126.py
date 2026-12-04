"""Align the two waterfront visitors to the visible paving, not the subdeck.

Run on the open stage with playback paused. Existing visitor outfits, poses,
positions and facing direction are retained. No scene file is saved.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel

ROOT=Sdf.Path('/Waterfront_Discussion_20261126')
BASE=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
PAVING=Sdf.Path('/World/Waterfront_Reference_Models/Overlook_stone_paving/Cube_002')
MARK='userProperties:visitorFeetOnVisiblePaving20261126'

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+str(path))
 return p

def bounds(s,p,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Could not measure '+str(p.GetPath()))
 return b

def shoes(s,anchor):
 model=req(s,anchor.GetPath().AppendChild('Model'))
 roots=[p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Root)]
 if len(roots)!=1:raise RuntimeError('Visitor skeleton root is missing.')
 skels=[p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdSkel.Skeleton)]
 meshes=[p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdGeom.Mesh) and '/Shoes/' in str(p.GetPath())]
 if len(skels)!=1 or len(meshes)!=1:raise RuntimeError('Visitor shoes or skeleton are ambiguous.')
 cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate)
 sq=cache.GetSkelQuery(UsdSkel.Skeleton(skels[0]));mq=cache.GetSkinningQuery(meshes[0]);points=UsdGeom.Mesh(meshes[0]).GetPointsAttr().Get()
 if not sq or not mq or not points:raise RuntimeError('Unable to inspect animated shoes.')
 return cache,sq,mq,meshes[0],points

def feet(query,t):
 _,sq,mq,mesh,orig=query;tc=Usd.TimeCode(t);points=type(orig)(orig)
 if not mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(tc),points,tc):raise RuntimeError('Unable to inspect shoes at frame '+str(t))
 mat=UsdGeom.XformCache(tc).GetLocalToWorldTransform(mesh);points=[mat.Transform(p) for p in points]
 return min(p[1] for p in points),sum(p[0] for p in points)/len(points),sum(p[2] for p in points)/len(points)

def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected a Y-up scene in centimetres.')
 start,end=s.GetStartTimeCode(),s.GetEndTimeCode()
 if start!=0 or end!=1240 or abs(s.GetTimeCodesPerSecond()-60)>1e-6:raise RuntimeError('Expected the 0–1240 waterfront timeline.')
 group=req(s,ROOT);base=req(s,BASE);paving=req(s,PAVING)
 if group.GetAttribute(MARK):raise RuntimeError('The paving alignment is already applied.')
 people=[]
 for name in ('Male','Female'):
  person=req(s,ROOT.AppendChild('Observer_'+name));anchor=req(s,person.GetPath().AppendChild('DistinctVisitor'));tr=anchor.GetAttribute('xformOp:translate')
  if not tr or tr.Get() is None:raise RuntimeError('Visitor movement is unavailable: '+name)
  times=tr.GetTimeSamples()
  if len(times)<2 or times[0]>start or times[-1]<end:raise RuntimeError('Visitor foot animation differs from expected: '+name)
  query=shoes(s,anchor)
  # The previously authored offset is to the structural deck, 7 cm below tile.
  for t in (start,(start+end)/2,end):
   b=bounds(s,base,t);tile=bounds(s,paving,t);difference=tile.GetMax()[1]-b.GetMax()[1]
   if not (1.<difference<20.):raise RuntimeError('The paving and subdeck relationship is unexpected.')
   low,x,z=feet(query,t);lo,hi=tile.GetMin(),tile.GetMax()
   if not(lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]):raise RuntimeError('A visitor is not above the paving at frame '+str(t))
   if abs(low-b.GetMax()[1])>2.:raise RuntimeError('Visitor feet are not in the expected starting position.')
  people.append((name,tr,times,query))
 before=layer.ExportToString()
 try:
  for name,tr,times,query in people:
   default=tr.Get();adjusted=[]
   for t in times:
    v=tr.Get(Usd.TimeCode(t));delta=bounds(s,paving,t).GetMax()[1]-bounds(s,base,t).GetMax()[1]
    adjusted.append((t,Gf.Vec3d(v[0],v[1]+delta+.08,v[2])))
   delta0=bounds(s,paving,start).GetMax()[1]-bounds(s,base,start).GetMax()[1]
   tr.Set(Gf.Vec3d(default[0],default[1]+delta0+.08,default[2]))
   for t,v in adjusted:tr.Set(v,Usd.TimeCode(t))
   gaps=[]
   for t in range(0,1241,2):
    floor=bounds(s,paving,t);low,x,z=feet(query,t);gap=low-floor.GetMax()[1];gaps.append(gap)
    if not(math.isfinite(gap) and -.05<=gap<=1.0):raise RuntimeError('%s foot contact failed at frame %s: %.2f cm.'%(name,t,gap))
    if not(floor.GetMin()[0]<=x<=floor.GetMax()[0] and floor.GetMin()[2]<=z<=floor.GetMax()[2]):raise RuntimeError(name+' moved beyond the paving.')
   print(name,'visible paving clearance: %.2f–%.2f cm, %d checks'%(min(gaps),max(gaps),len(gaps)))
  group.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True)
 except Exception as exc:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the original scene edits; do not save.') from exc
  raise RuntimeError('The scene was restored; the foot correction was not applied: '+str(exc)) from exc
 print('Visitor feet aligned with visible paving. The scene was not saved.')

if __name__=='__main__':
 import omni.timeline,omni.usd
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before applying the fix.')
 apply(omni.usd.get_context().get_stage())
