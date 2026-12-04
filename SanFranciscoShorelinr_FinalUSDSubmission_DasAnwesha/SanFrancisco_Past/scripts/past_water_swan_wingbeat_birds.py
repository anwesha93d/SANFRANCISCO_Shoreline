"""Move the winged swan to water near the foreground and quicken its wings.

Run paused in SanFrancisco_Past.usd with the foreground island and the water
next to it visible in the active viewport. No scene is saved automatically.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Usd,UsdGeom

HERE=Path(__file__).resolve().parent
SWANS='/Past_Cinematic_Swans_20261129'
WILD='/Past_Wildlife_And_Fog_20261129'
MARK='/Past_Water_Swan_Wingbeat_Birds_20261129'

def need(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene item: '+path)
 return p

def apply(stage,view,projection):
 if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open SanFrancisco_Past.usd first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):print('The faster wingbeat and lower birds are already applied.');return
 if view is None or projection is None:raise RuntimeError('Open the foreground viewport first.')
 helperfile=HERE/'past_cinematic_sun_swans_fog.py'
 if not helperfile.is_file():raise RuntimeError('The earlier shoreline helper is missing.')
 spec=importlib.util.spec_from_file_location('past_surface_helper',str(helperfile));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 water=need(stage,'/Past_Realistic_Ocean_20261129/Water');swan=need(stage,SWANS+'/WaterSwan');model=need(stage,SWANS+'/WaterSwan/Model')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start:raise RuntimeError('The timeline is invalid.')
 bounds=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);waterbox=bounds.ComputeWorldBound(water).ComputeAlignedRange()
 if waterbox.IsEmpty():raise RuntimeError('The ocean surface could not be measured.')
 sea=waterbox.GetMax()[1];front=[];rocks=[];mountains=[]
 for p in need(stage,'/World').GetChildren():
  n=p.GetName()
  if n.startswith('Gardening__Park__Landscape'):
   b=bounds.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():front.append((b,helper.surface_sampler(stage,p,start)))
  elif n.startswith('Moss_Rock'):
   b=bounds.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():rocks.append(b)
  elif n.startswith('Hero_Mountain'):
   b=bounds.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():mountains.append(b)
 if not front:raise RuntimeError('The foreground landscape is not loaded.')
 def height(x,z):
  values=[]
  for box,fn in front:
   lo,hi=box.GetMin(),box.GetMax()
   if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
    y=fn(x,z)
    if y is not None:values.append(y)
  return max(values) if values else None
 def project(x,y,z):
  q=Gf.Vec4d(x,y,z,1.)*view*projection
  return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
 move=swan.GetAttribute('xformOp:translate');times=move.GetTimeSamples()
 if not times:raise RuntimeError('The winged swan has no position animation.')
 base=move.Get(Usd.TimeCode(start));eye=view.GetInverse().ExtractTranslation()
 if base is None:raise RuntimeError('The winged swan position is unavailable.')
 focus=project(base[0],base[1]+100,base[2]);choices=[]
 for distance in (350,500,650,800,1000,1200,1450,1700,2000,2400,2800,3200):
  for degrees in range(0,360,12):
   x=base[0]+distance*math.cos(math.radians(degrees));z=base[2]+distance*math.sin(math.radians(degrees));lo,hi=waterbox.GetMin(),waterbox.GetMax()
   if not(lo[0]+200<x<hi[0]-200 and lo[2]+200<z<hi[2]-200):continue
   center=project(x,sea+95,z)
   if not center:continue
   # Keep the head and wing tips in frame, not just the swan's origin.
   pts=[project(x+dx,sea+dy,z+dz) for dx,dy,dz in ((0,20,0),(0,225,0),(-175,110,0),(175,110,0),(0,110,-175),(0,110,175))]
   if any(p is None or abs(p[0])>.91 or abs(p[1])>.91 for p in pts):continue
   area=[height(x+dx,z+dz) for dx,dz in ((0,0),(-160,0),(160,0),(0,-160),(0,160),(-110,-110),(110,110))]
   if any(y is not None and y>sea-8 for y in area):continue
   if any(b.GetMin()[0]-75<x<b.GetMax()[0]+75 and b.GetMin()[2]-75<z<b.GetMax()[2]+75 and b.GetMax()[1]>sea for b in rocks):continue
   nearby=[height(x+dx,z+dz) for dx,dz in ((-450,0),(450,0),(0,-450),(0,450),(-320,-320),(320,320),(-320,320),(320,-320),(-650,0),(650,0),(0,-650),(0,650))]
   near_shore=any(y is not None and y>sea+2 for y in nearby)
   if not near_shore:continue
   visible=True
   for q in (.6,.75,.85,.92):
    px=eye[0]+q*(x-eye[0]);pz=eye[2]+q*(z-eye[2]);py=eye[1]+q*(sea+110-eye[1]);h=height(px,pz)
    if h is not None and h>py-10:visible=False;break
   if not visible:continue
   targetx=(focus[0]-.35) if focus else -.2;targety=(focus[1]-.06) if focus else -.45
   score=distance/1400.+3*(center[0]-targetx)**2+2*(center[1]-targety)**2
   choices.append((score,x,z,center,distance))
 if not choices:raise RuntimeError('No unobstructed water beside the foreground fits this view. Frame the island and its adjacent water, then retry; no scene changes were made.')
 _,x,z,screen,distance=min(choices)
 dest=next((p for p in Usd.PrimRange(model) if p.GetTypeName()=='SkelAnimation'),None)
 asset=HERE.parent/'assets'/'rigged_swan'/'rigged_swan_spread.usdc'
 if not dest or not asset.is_file():raise RuntimeError('The wing-spreading swan animation is unavailable.')
 source_stage=Usd.Stage.Open(str(asset));source=next((p for p in source_stage.Traverse() if p.GetTypeName()=='SkelAnimation'),None)
 if not source or list(source.GetAttribute('joints').Get())!=list(dest.GetAttribute('joints').Get()):raise RuntimeError('The wing animation does not match the swan rig.')
 rotation=dest.GetAttribute('rotations');src=source.GetAttribute('rotations')
 if not rotation or not src or not src.GetTimeSamples():raise RuntimeError('The wing animation is incomplete.')
 birds=[need(stage,WILD+'/Gull_%d'%i) for i in range(1,5)];bird_data=[];safe_lower=250.
 for bird in birds:
  a=bird.GetAttribute('xformOp:translate');samples=[(t,a.Get(t)) for t in a.GetTimeSamples()]
  if not samples or any(v is None for t,v in samples):raise RuntimeError('The existing bird flight is incomplete.')
  for t,v in samples:
   for b in mountains:
    lo,hi=b.GetMin(),b.GetMax()
    if lo[0]-100<v[0]<hi[0]+100 and lo[2]-100<v[2]<hi[2]+100:safe_lower=min(safe_lower,v[1]-hi[1]-100.)
  bird_data.append((a,samples))
 lower=max(0.,safe_lower);oldmove=[(t,move.Get(t)) for t in times];old_y=oldmove[0][1][1]
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  for t,v in oldmove:
   # Keep the original very small bob while placing the body at water level.
   move.Set(Gf.Vec3d(x,sea-15.+max(-1.,min(1.,v[1]-old_y)),z),Usd.TimeCode(t))
  for t in rotation.GetTimeSamples():rotation.ClearAtTime(t)
  for j in range(201):
   t=start+(end-start)*j/200.;phase=(4.*j/200.)%1.;source_t=400.*phase
   v=src.Get(Usd.TimeCode(source_t))
   if v is None or not rotation.Set(v,Usd.TimeCode(t)):raise RuntimeError('Could not write the wing animation.')
  for a,samples in bird_data:
   for t,v in samples:a.Set(Gf.Vec3d(v[0],v[1]-lower,v[2]),Usd.TimeCode(t))
  UsdGeom.Imageable(swan).MakeVisible();UsdGeom.Imageable(model).MakeVisible()
  print('Winged swan is on water near the foreground with four wing cycles; birds lowered',round(lower),'cm. Scene not saved.')
  print('Water position:',round(x),round(z),'distance from foreground swan:',round(distance),'cm; screen:',tuple(round(i,2) for i in screen))
  if lower<75:print('Bird lowering was limited to keep the flight clear of the mountain bounds.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene. Do not save.')
  raise

if __name__=='__main__':
 import omni.timeline,omni.usd
 from omni.kit.viewport.utility import get_active_viewport
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 viewport=get_active_viewport()
 if not viewport:raise RuntimeError('Open the foreground viewport first.')
 apply(omni.usd.get_context().get_stage(),viewport.view,viewport.projection)
