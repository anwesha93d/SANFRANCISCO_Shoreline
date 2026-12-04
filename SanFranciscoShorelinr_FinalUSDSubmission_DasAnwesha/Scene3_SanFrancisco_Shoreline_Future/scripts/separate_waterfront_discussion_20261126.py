"""Move the two graph observers to a quieter area on the existing waterfront.

Their authored poses, conversations, and vertical movement are preserved.
The existing walkers, graph, furniture, water, and camera are not changed.
Run on the open stage with playback paused; this script never saves the USD.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom

ROOT=Sdf.Path('/Waterfront_Discussion_20261126')
WALKERS=Sdf.Path('/Waterfront_Pedestrian_Preview')
DECK=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
BENCHES=[Sdf.Path('/World/Waterfront_Reference_Models/Bench_back'),Sdf.Path('/World/Waterfront_Reference_Models/Bench_seat')]
GRAPH=Sdf.Path('/SeaLevelDisplay_Installed/ProjectionGraph/Trajectory')
MARK=ROOT.AppendChild('Separated_Observers_20261126')

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required waterfront element missing: '+str(path))
 return p
def bbox(cache,p):
 b=cache.ComputeWorldBound(p).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(p.GetPath()))
 return b
def overlap_xz(a,b,margin=0.):
 return all(a.GetMin()[i]<b.GetMax()[i]+margin and a.GetMax()[i]>b.GetMin()[i]-margin for i in (0,2))
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The discussion group has already been moved.')
 for p in (ROOT,WALKERS,DECK,GRAPH)+tuple(BENCHES):req(s,p)
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1.e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode())
 if end<=start or end-start>5000:raise RuntimeError('Unexpected timeline range.')
 group=req(s,ROOT);matrix=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(group)
 if any(abs(matrix[i][j]-(1. if i==j else 0.))>1e-6 for i in range(3) for j in range(3)) or abs(matrix[3][0])>1e-6 or abs(matrix[3][2])>1e-6:raise RuntimeError('Discussion group orientation differs from expected.')
 people=[]
 for sex in ('Male','Female'):
  p=req(s,ROOT.AppendChild('Observer_'+sex));tr=p.GetAttribute('xformOp:translate');rot=p.GetAttribute('xformOp:rotateY')
  if not tr or not rot or tr.GetTimeSamples() or not rot.GetTimeSamples() or tr.Get() is None:raise RuntimeError('Observer motion differs from the expected scene: '+sex)
  people.append((p,tr,rot))
 walkers=[p for p in req(s,WALKERS).GetChildren() if p.GetName().startswith('Person_') and UsdGeom.Imageable(p).ComputeVisibility()!=UsdGeom.Tokens.invisible]
 if len(walkers)<2:raise RuntimeError('The existing pedestrian paths are unavailable.')
 initial=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy'],useExtentsHint=False);deck=bbox(initial,req(s,DECK));lo,hi=deck.GetMin(),deck.GetMax()
 if not (550<float(hi[0]-lo[0])<650 and 1100<float(hi[2]-lo[2])<1300):raise RuntimeError('The waterfront deck size differs from expected.')
 targets=((float(hi[0])-135.,float(hi[2])-189.,-26.),(float(hi[0])-65.,float(hi[2])-79.,-34.))
 start_snapshot=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(s,MARK)
  for (_,tr,rot),(x,z,turn) in zip(people,targets):
   v=tr.Get();tr.Set(type(v)(x,v[1],z));default=rot.Get()
   if default is not None:rot.Set(type(default)(default+turn))
   values=[(t,rot.Get(Usd.TimeCode(t))) for t in rot.GetTimeSamples()]
   for t,v in values:rot.Set(type(v)(v+turn),Usd.TimeCode(t))
  times=set([start,end]);t=start
  while t<end:times.add(t);t+=20.
  for _,_,a in people:times.update(x for x in a.GetTimeSamples() if start<=x<=end)
  for t in sorted(times):
   cache=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False);surface=bbox(cache,req(s,DECK));actors=[bbox(cache,p) for p,_,_ in people]
   if overlap_xz(actors[0],actors[1],1.):raise RuntimeError('Observers would overlap at frame '+str(t))
   for a in actors:
    if a.GetMin()[0]<surface.GetMin()[0]+15 or a.GetMax()[0]>surface.GetMax()[0]-15 or a.GetMin()[2]<surface.GetMin()[2]+20 or a.GetMax()[2]>surface.GetMax()[2]-24:raise RuntimeError('An observer would cross a deck edge at frame '+str(t))
    for p in BENCHES:
     if overlap_xz(a,bbox(cache,req(s,p)),2.):raise RuntimeError('An observer would overlap a bench at frame '+str(t))
   xf=UsdGeom.XformCache(Usd.TimeCode(t));origins=[xf.GetLocalToWorldTransform(p).ExtractTranslation() for p,_,_ in people]
   for p in walkers:
    q=xf.GetLocalToWorldTransform(p).ExtractTranslation()
    if any(math.hypot(v[0]-q[0],v[2]-q[2])<150. for v in origins):raise RuntimeError('An observer is too close to a pedestrian at frame '+str(t))
   graph=bbox(cache,req(s,GRAPH))
   if any(a.GetMin()[2]<graph.GetMax()[2]+30 for a in actors):raise RuntimeError('An observer could block the graph at frame '+str(t))
  print('Discussion group moved beside the graph and away from pedestrian routes. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(start_snapshot) or layer.ExportToString()!=start_snapshot:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
