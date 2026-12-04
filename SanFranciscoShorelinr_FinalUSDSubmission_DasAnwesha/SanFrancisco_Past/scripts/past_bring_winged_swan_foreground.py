"""Place the wing-spreading swan visibly on the foreground grassland.

Run paused, with the grassland and walking swan in the active viewport.
The sun remains lighting the scene; the camera-visible disk stays hidden.
"""
import importlib.util, math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

HERE=Path(__file__).resolve().parent
SWANS='/Past_Cinematic_Swans_20261129'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene item: '+path)
 return p

def apply(stage,view,projection):
 if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the past scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if view is None or projection is None:raise RuntimeError('Open the foreground viewport first.')
 spec=importlib.util.spec_from_file_location('past_ground_helper',str(HERE/'past_cinematic_sun_swans_fog.py'))
 helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 water=need(stage,'/Past_Realistic_Ocean_20261129/Water');walking=need(stage,SWANS+'/WalkingSwan');swimmer=need(stage,SWANS+'/WaterSwan')
 cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);sea=cache.ComputeWorldBound(water).ComputeAlignedRange().GetMax()[1]
 wm=walking.GetAttribute('xformOp:translate');move=swimmer.GetAttribute('xformOp:translate');turn=swimmer.GetAttribute('xformOp:rotateY')
 wpos=wm.Get(Usd.TimeCode(0));times=move.GetTimeSamples();angles=turn.GetTimeSamples()
 if wpos is None or not times or not angles:raise RuntimeError('The existing swan animation is unavailable.')
 front=[];obstacles=[];grass=[]
 for p in need(stage,'/World').GetChildren():
  if p.GetName().startswith('Gardening__Park__Landscape'):
   b=cache.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():front.append((b,helper.surface_sampler(stage,p,0)))
   shader=stage.GetPrimAtPath(str(p.GetPath())+'/Materials/model/tex_emissive')
   if shader and shader.IsA(UsdShade.Shader):grass.append(shader)
  elif p.GetName().startswith(('Moss_Rock','Fountain_Grass','Grass_Short','Forsythia')):
   b=cache.ComputeWorldBound(p).ComputeAlignedRange()
   if not b.IsEmpty():obstacles.append(b)
 if not front:raise RuntimeError('The grassland mesh is not loaded.')
 def height(x,z):
  hits=[]
  for box,fn in front:
   lo,hi=box.GetMin(),box.GetMax()
   if lo[0]<=x<=hi[0] and lo[2]<=z<=hi[2]:
    v=fn(x,z)
    if v is not None:hits.append(v)
  return max(hits) if hits else None
 def project(p):
  q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
  return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
 eye=view.GetInverse().ExtractTranslation();walkq=project((wpos[0],wpos[1]+100,wpos[2]));options=[]
 # Work around the walking bird and test actual surfaces, full swan bounds,
 # intervening terrain and the active viewport, not a simulated camera.
 for dist in (350,500,650,800,1000,1250,1500,1800):
  for deg in range(0,360,12):
   x=wpos[0]+dist*math.cos(math.radians(deg));z=wpos[2]+dist*math.sin(math.radians(deg));y=height(x,z)
   if y is None or y<sea+50:continue
   corners=[project((x+dx,y+dy,z+dz)) for dx,dy,dz in ((0,0,0),(0,230,0),(-160,100,0),(160,100,0),(0,100,-160),(0,100,160))]
   if any(q is None or abs(q[0])>.88 or abs(q[1])>.86 for q in corners):continue
   q=project((x,y+115,z));d=math.sqrt((x-eye[0])**2+(y-eye[1])**2+(z-eye[2])**2)
   if d<800:continue
   local=[height(x+dx,z+dz) for dx,dz in ((-65,0),(65,0),(0,-65),(0,65))]
   if any(v is None or v<sea+35 for v in local) or max(abs(v-y) for v in local)>65:continue
   blocked=False
   for fraction in (.45,.60,.72,.82,.90,.95):
    xx=eye[0]+(x-eye[0])*fraction;zz=eye[2]+(z-eye[2])*fraction;yy=eye[1]+(y+115-eye[1])*fraction
    surface=height(xx,zz)
    if surface is not None and surface>yy-15:blocked=True;break
   if blocked:continue
   obstacle=any(b.GetMin()[0]-80<x<b.GetMax()[0]+80 and b.GetMin()[2]-80<z<b.GetMax()[2]+80 and b.GetMax()[1]>y+20 for b in obstacles)
   if walkq:
    targetx=walkq[0]-.28 if walkq[0]>-.2 else walkq[0]+.28;targety=walkq[1]-.02
   else:targetx=.20;targety=-.40
   score=(q[0]-targetx)**2*3+(q[1]-targety)**2*2+max(0,d-9000)/25000.+dist/20000.+(3 if obstacle else 0)
   options.append((score,x,y,z,q,d,obstacle))
 if not options:raise RuntimeError('Could not find an unobstructed patch visible in this view. Frame the foreground grassland and try again; the scene was not changed.')
 _,x,y,z,q,d,obstacle=min(options)
 if obstacle:print('Note: nearby vegetation may overlap the swan from some viewpoints.')
 oldpos=[(t,move.Get(t)) for t in times];oldrot=[(t,turn.Get(t)) for t in angles]
 if any(v is None for t,v in oldpos+oldrot):raise RuntimeError('Swan keyframes are unavailable.')
 heading=math.degrees(math.atan2(eye[0]-x,eye[2]-z))
 before=layer.ExportToString()
 try:
  sun=need(stage,'/Environment/DistantLight');visible=sun.GetAttribute('visibleInPrimaryRay')
  if not visible:visible=sun.CreateAttribute('visibleInPrimaryRay',Sdf.ValueTypeNames.Bool,custom=True)
  visible.Set(False)
  for p in grass:
   shader=UsdShade.Shader(p);scale=shader.GetInput('scale') or shader.CreateInput('scale',Sdf.ValueTypeNames.Float4)
   old=scale.Get() or Gf.Vec4f(1,1,1,1)
   scale.Set(Gf.Vec4f(min(old[0],.688),min(old[1],.616),min(old[2],.640),old[3]))
  for t,v in oldpos:move.Set(Gf.Vec3d(x,y+5.,z),Usd.TimeCode(t))
  for t,v in oldrot:turn.Set(float(heading),Usd.TimeCode(t))
  UsdGeom.Imageable(swimmer).MakeVisible()
  model=stage.GetPrimAtPath(SWANS+'/WaterSwan/Model')
  if model:UsdGeom.Imageable(model).MakeVisible()
  print('Winged swan placed on foreground grassland, facing the camera. Sun disk hidden; grass toned down. Scene not saved.')
  print('Position:',round(x),round(y+5),round(z),'distance from camera:',round(d),'screen:',tuple(round(v,2) for v in q))
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore scene; do not save.')
  raise

if __name__=='__main__':
 import omni.timeline,omni.usd
 from omni.kit.viewport.utility import get_active_viewport
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 viewport=get_active_viewport()
 if not viewport:raise RuntimeError('Open the foreground viewport first.')
 apply(omni.usd.get_context().get_stage(),viewport.view,viewport.projection)
