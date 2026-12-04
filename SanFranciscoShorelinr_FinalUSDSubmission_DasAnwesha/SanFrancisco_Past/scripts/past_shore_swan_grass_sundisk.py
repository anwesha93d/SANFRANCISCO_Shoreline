"""Hide only the sun's camera disk and move the water swan near shore.

Run paused in the open past scene with the foreground and nearby water visible.
The existing sky, sun lighting, bird paths and walking swan stay in place.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

MARK='/Past_Shore_Swan_Grass_Sundisk_20261129'
HERE=Path(__file__).resolve().parent
SWANS='/Past_Cinematic_Swans_20261129'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene item: '+path)
 return p

def apply(stage,view,projection):
 if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open SanFrancisco_Past.usd first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):print('The shoreline swan update is already present.');return
 if view is None or projection is None:raise RuntimeError('Open the foreground viewport first.')
 helper_path=HERE/'past_cinematic_sun_swans_fog.py'
 spec=importlib.util.spec_from_file_location('past_surface_helper',str(helper_path));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 sun=need(stage,'/Environment/DistantLight');water=need(stage,'/Past_Realistic_Ocean_20261129/Water')
 walking=need(stage,SWANS+'/WalkingSwan');swimmer=need(stage,SWANS+'/WaterSwan')
 wm=walking.GetAttribute('xformOp:translate');sm=swimmer.GetAttribute('xformOp:translate');turn=swimmer.GetAttribute('xformOp:rotateY')
 wt=wm.GetTimeSamples();st=sm.GetTimeSamples();rt=turn.GetTimeSamples()
 if not wt or not st:raise RuntimeError('The swan animation is missing.')
 wp=[wm.Get(t) for t in wt];cx=sum(v[0] for v in wp)/len(wp);cz=sum(v[2] for v in wp)/len(wp)
 cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);wb=cache.ComputeWorldBound(water).ComputeAlignedRange();sea=wb.GetMax()[1]
 front=[];rocks=[];grass=[]
 for p in need(stage,'/World').GetChildren():
  name=p.GetName()
  if name.startswith('Gardening__Park__Landscape'):
   b=cache.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():front.append((b,helper.surface_sampler(stage,p,0)))
   sh=stage.GetPrimAtPath(str(p.GetPath())+'/Materials/model/tex_emissive')
   if sh and sh.IsA(UsdShade.Shader):grass.append(sh)
  elif name.startswith('Moss_Rock'):
   b=cache.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():rocks.append(b)
 if not front:raise RuntimeError('The foreground landscape is unavailable.')
 def h(x,z):
  heights=[]
  for b,fn in front:
   lo,hi=b.GetMin(),b.GetMax()
   if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
    y=fn(x,z)
    if y is not None:heights.append(y)
  return max(heights) if heights else None
 def project(x,y,z):
  q=Gf.Vec4d(x,y,z,1)*view*projection
  return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
 target=project(cx,wm.Get(wt[0])[1]+50,cz);eye=view.GetInverse().ExtractTranslation();candidates=[]
 for dist in (400,550,700,850,1000,1200,1400,1600,1800,2100,2400,2800):
  for deg in range(0,360,10):
   x=cx+dist*math.cos(math.radians(deg));z=cz+dist*math.sin(math.radians(deg))
   lo,hi=wb.GetMin(),wb.GetMax()
   if not (lo[0]+200<x<hi[0]-200 and lo[2]+200<z<hi[2]-200):continue
   q=project(x,sea+80,z)
   if not q or not (-.94<q[0]<.92 and -.94<q[1]<.65):continue
   footprint=[h(x+dx,z+dz) for dx,dz in ((0,0),(-180,0),(180,0),(0,-180),(0,180),(-120,-120),(120,120))]
   if any(v is not None and v>sea-8 for v in footprint):continue
   if any(b.GetMin()[0]-100<x<b.GetMax()[0]+100 and b.GetMin()[2]-100<z<b.GetMax()[2]+100 and b.GetMax()[1]>sea for b in rocks):continue
   # Seek water close to an actual above-water part of the foreground.
   shore=[h(x+dx,z+dz) for dx,dz in ((-400,0),(400,0),(0,-400),(0,400),(-280,-280),(280,280),(-280,280),(280,-280))]
   near=any(v is not None and v>sea+2 for v in shore)
   dxscreen=(q[0]-(target[0]-.22)) if target else q[0]+.1
   dyscreen=(q[1]-target[1]) if target else q[1]+.5
   distance_to_eye=math.sqrt((x-eye[0])**2+(sea-eye[1])**2+(z-eye[2])**2)
   score=(0 if near else 2.)+dist/1200.+2.*dxscreen*dxscreen+2.*dyscreen*dyscreen+max(0,distance_to_eye-9000)/30000.
   candidates.append((score,x,z,near))
 if not candidates:raise RuntimeError('No clear water next to the foreground is visible; frame the foreground and nearby water and run again.')
 score,x,z,near=min(candidates)
 if not near:print('Warning: a clear patch immediately beside the shoreline could not be confirmed.')
 oldsm=[(t,sm.Get(t)) for t in st];oldrt=[(t,turn.Get(t)) for t in rt] if rt else [(0,turn.Get())]
 if any(v is None for t,v in oldsm+oldrt):raise RuntimeError('Swan transform values are unavailable.')
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  visible=sun.GetAttribute('visibleInPrimaryRay')
  if not visible:visible=sun.CreateAttribute('visibleInPrimaryRay',Sdf.ValueTypeNames.Bool,custom=True)
  visible.Set(False)
  for t,v in oldsm:sm.Set(Gf.Vec3d(x,v[1],z),Usd.TimeCode(t))
  for t,v in oldrt:turn.Set(float(v+180.),Usd.TimeCode(t))
  UsdGeom.Imageable(swimmer).MakeVisible()
  for sh in grass:
   shader=UsdShade.Shader(sh);a=shader.GetInput('scale')
   if not a:a=shader.CreateInput('scale',Sdf.ValueTypeNames.Float4)
   old=a.Get() or Gf.Vec4f(1,1,1,1);a.Set(Gf.Vec4f(old[0]*.8,old[1]*.8,old[2]*.8,old[3]))
  print('Sun disk hidden; winged swan turned and moved next to foreground; grass darkened 20%. Scene not saved.')
  print('Swan position:',round(x),round(z),'distance from walking swan:',round(math.hypot(x-cx,z-cz)),'cm; near shore:',near,'landscape materials:',len(grass))
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the stage. Do not save.')
  raise

if __name__=='__main__':
 import omni.timeline,omni.usd
 from omni.kit.viewport.utility import get_active_viewport
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 vp=get_active_viewport()
 if not vp:raise RuntimeError('Open the shoreline viewport first.')
 apply(omni.usd.get_context().get_stage(),vp.view,vp.projection)
