"""Correct wildlife and golden-hour lighting in the open past scene.

Pause playback and show the shoreline, open water and sky before running.
Changes are made to the current editable stage and are not saved automatically.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parent/'assets'
SWANS='/Past_Cinematic_Swans_20261129'
WILD='/Past_Wildlife_And_Fog_20261129'
OCEAN='/Past_Realistic_Ocean_20261129'
MARK='/Past_Cinematic_Wildlife_Correction_20261129'

def prim(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing required scene item: '+path)
 return p

def write_keys(attr,values):
 if not attr or attr.GetConnections():raise RuntimeError('Animation control unavailable.')
 for t in attr.GetTimeSamples():attr.ClearAtTime(t)
 for t,v in values:
  if v is None or not attr.Set(v,Usd.TimeCode(t)):raise RuntimeError('Could not animate '+str(attr.GetPath()))

def smooth(q):
 q=max(0.,min(1.,q));return q*q*(3-2*q)

def apply(stage,view,projection):
 if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the past scene first.')
 layer=stage.GetRootLayer()
 if not layer.permissionToEdit or stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):print('This correction is already in the scene.');return
 if view is None or projection is None:raise RuntimeError('Open the shoreline viewport before running.')
 end=float(stage.GetEndTimeCode())
 if end<400:raise RuntimeError('The past scene timeline is shorter than expected.')
 end=max(end,800.)
 skyfile=ASSETS/'past_sunset_sunless.hdr'
 if not skyfile.is_file():raise RuntimeError('The softened sunset sky file is missing: '+str(skyfile))
 helper_file=HERE/'past_cinematic_sun_swans_fog.py'
 spec=importlib.util.spec_from_file_location('surface_helper',str(helper_file));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 water=prim(stage,OCEAN+'/Water');world=prim(stage,'/World');sun=prim(stage,'/Environment/DistantLight');sky=prim(stage,'/Environment/Sky')
 land=prim(stage,SWANS+'/WalkingSwan');swimmer=prim(stage,SWANS+'/WaterSwan')
 bs=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']);waterbox=bs.ComputeWorldBound(water).ComputeAlignedRange()
 if waterbox.IsEmpty():raise RuntimeError('Ocean surface is not available.')
 sea=waterbox.GetMax()[1]
 foreground=[];mountains=[];rocks=[];grass=[]
 for p in world.GetChildren():
  if p.GetName().startswith('Gardening__Park__Landscape'):
   box=bs.ComputeWorldBound(p).ComputeAlignedRange()
   if not box.IsEmpty():foreground.append((box,helper.surface_sampler(stage,p,0)))
   shader=stage.GetPrimAtPath(str(p.GetPath())+'/Materials/model/tex_emissive')
   if shader and shader.IsA(UsdShade.Shader):grass.append(shader)
  elif p.GetName().startswith('Hero_Mountain'):
   box=bs.ComputeWorldBound(p).ComputeAlignedRange()
   if not box.IsEmpty():mountains.append(box)
  elif p.GetName().startswith('Moss_Rock'):
   box=bs.ComputeWorldBound(p).ComputeAlignedRange()
   if not box.IsEmpty():rocks.append(box)
 if not foreground or not mountains:raise RuntimeError('The foreground landscape or mountains are not loaded.')
 def height(x,z):
  vals=[]
  for box,fn in foreground:
   mn,mx=box.GetMin(),box.GetMax()
   if mn[0]<=x<=mx[0] and mn[2]<=z<=mx[2]:
    y=fn(x,z)
    if y is not None:vals.append(y)
  return max(vals) if vals else None
 def project(p):
  q=Gf.Vec4d(p[0],p[1],p[2],1)*view*projection
  return (q[0]/q[3],q[1]/q[3]) if q[3]>0 else None
 def distance(a,b):return math.sqrt(sum((a[j]-b[j])**2 for j in range(3)))
 eye=view.GetInverse().ExtractTranslation()
 move=land.GetAttribute('xformOp:translate');oldtimes=move.GetTimeSamples()
 if not oldtimes:raise RuntimeError('The walking swan position is missing.')
 positions=[move.Get(t) for t in oldtimes];cx=sum(p[0] for p in positions)/len(positions);cz=sum(p[2] for p in positions)/len(positions)
 route=None
 for amplitude in (100.,85.,70.,55.,40.):
  points=[]
  for j in range(161):
   t=end*j/160.;x=cx-amplitude*math.cos(4*math.pi*t/end);y=height(x,cz)
   if y is None or y<sea+4:break
   points.append((t,Gf.Vec3d(x,y+1,cz)))
  if len(points)==161 and max(abs(a[1][1]-b[1][1]) for a,b in zip(points,points[1:]))<6:
   route=points;break
 if not route:raise RuntimeError('Could not find a smooth walking surface for the swan. No changes made.')
 lo,hi=waterbox.GetMin(),waterbox.GetMax();choices=[]
 for dist in (250,350,450,600,800,1000,1400,1800,2300,3000,4000,5500):
  for deg in range(0,360,12):
   x=cx+dist*math.cos(math.radians(deg));z=cz+dist*math.sin(math.radians(deg))
   if not (lo[0]+200<x<hi[0]-200 and lo[2]+200<z<hi[2]-200):continue
   q=project((x,sea+70,z))
   if not q or not (-1.5<q[0]<1.5 and -1.5<q[1]<.6):continue
   if any(h is not None and h>sea-12 for h in (height(x+dx,z+dz) for dx,dz in ((0,0),(-140,0),(140,0),(0,-140),(0,140)))):continue
   if any(b.GetMin()[0]-100<x<b.GetMax()[0]+100 and b.GetMin()[2]-100<z<b.GetMax()[2]+100 and b.GetMax()[1]>sea for b in rocks):continue
   # Prefer a visible, fairly near swan, avoiding the bottom of the image.
   in_frame=-.90<q[0]<.75 and -.93<q[1]<.38
   d=distance(eye,(x,sea,z));score=(0 if in_frame else 100)+(q[0]+.34)**2+1.8*(q[1]+.60)**2+max(0.,d-7000)/40000.
   choices.append((score,x,z,in_frame))
 if choices:_,wx,wz,water_in_frame=min(choices)
 else:
  oldwater=swimmer.GetAttribute('xformOp:translate').Get(Usd.TimeCode(0))
  if oldwater is None:raise RuntimeError('The water swan position is unavailable.')
  wx,wz,water_in_frame=oldwater[0],oldwater[2],False
 models=[prim(stage,SWANS+'/'+name+'/Model') for name in ('WalkingSwan','WaterSwan')]
 anims=[]
 for model,assetname in zip(models,('rigged_swan_walk_loop.usdc','rigged_swan_spread.usdc')):
  dst=next((p for p in Usd.PrimRange(model) if p.GetTypeName()=='SkelAnimation'),None)
  asset=ASSETS/'rigged_swan'/assetname
  if not dst or not asset.is_file():raise RuntimeError('The swan animation asset is missing: '+str(asset))
  source=Usd.Stage.Open(str(asset));src=next((p for p in source.Traverse() if p.GetTypeName()=='SkelAnimation'),None)
  if not src or list(src.GetAttribute('joints').Get())!=list(dst.GetAttribute('joints').Get()):raise RuntimeError('The swan rig differs from the source asset.')
  anims.append((source,src,dst))
 birds=[prim(stage,WILD+'/Gull_%d'%i) for i in range(1,5)]
 old=[birds[0].GetAttribute('xformOp:translate').Get(t) for t in birds[0].GetAttribute('xformOp:translate').GetTimeSamples()]
 if not old:raise RuntimeError('The bird flight controls are missing.')
 centerx=sum(p[0] for p in old)/len(old);centerz=sum(p[2] for p in old)/len(old);top=max(b.GetMax()[1] for b in mountains)
 flights=[]
 for dx in (0,-1800,1800,-4000,4000):
  for dz in (0,-2500,2500,-6000,6000,-10000,10000):
   for radius in (1800.,1400.,1000.,700.):
    for y in (top+100.,top+300.,top+650.):
     pts=[(centerx+dx+radius*math.cos(2*math.pi*j/24),y,centerz+dz+220*math.sin(2*math.pi*j/24)) for j in range(24)]
     if min(distance(eye,p) for p in pts)<3500:continue
     visible=[q for q in (project(p) for p in pts) if q and -.9<q[0]<.9 and -.15<q[1]<.80]
     spread=max(q[0] for q in visible)-min(q[0] for q in visible) if len(visible)>1 else 0
     score=len(visible)*3+min(spread,1.5)*8-(abs(dx)+abs(dz))/50000.
     flights.append((score,len(visible),radius,y,centerx+dx,centerz+dz))
 if not flights:raise RuntimeError('No valid high bird flight path was found.')
 _,visible,radius,alt,bx,bz=max(flights)
 sunrot=sun.GetAttribute('xformOp:rotateXYZ');skyrot=sky.GetAttribute('xformOp:rotateXYZ')
 base=sunrot.Get(Usd.TimeCode(0));skybase=skyrot.Get(Usd.TimeCode(0))
 if base is None or skybase is None:raise RuntimeError('The sunlight controls are unavailable.')
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK);stage.SetEndTimeCode(end)
  sky.GetAttribute('inputs:texture:file').Set(Sdf.AssetPath(str(skyfile).replace('\\','/')))
  write_keys(skyrot,[(0,skybase),(end,skybase)])
  write_keys(sunrot,[(0,base),(end,Gf.Vec3f(base[0]-1.4,base[1]+4.,base[2]))])
  sun.GetAttribute('inputs:enableColorTemperature').Set(True);sun.GetAttribute('inputs:colorTemperature').Set(3450.)
  sun.GetAttribute('inputs:exposure').Set(9.5)
  sky.GetAttribute('inputs:color').Set(Gf.Vec3f(1.,.89,.75))
  for shader in grass:
   UsdShade.Shader(shader).CreateInput('scale',Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(.86,.77,.80,1.))
  write_keys(move,route)
  turns=[]
  for j in range(161):
   t=end*j/160.;cycles=2*t/end;whole=math.floor(cycles);q=cycles-whole
   if q<.20:heading=90.
   elif q<.30:heading=90.+180*smooth((q-.20)/.10)
   elif q<.70:heading=270.
   elif q<.80:heading=270.+180*smooth((q-.70)/.10)
   else:heading=450.
   turns.append((t,float(heading+360*whole)))
  write_keys(land.GetAttribute('xformOp:rotateY'),turns)
  # Restore the authored leg motion; retain a slow, recognizable gait.
  for which,(_,source,dest) in enumerate(anims):
   for name in ('rotations','translations','scales'):
    src=source.GetAttribute(name);dst=dest.GetAttribute(name)
    if not src.GetTimeSamples():continue
    values=[]
    for j in range(201):
     t=end*j/200.
     source_t=(t*.8)%60. if which==0 else 140.+60*math.sin(4*math.pi*t/end)
     values.append((t,src.Get(Usd.TimeCode(source_t))))
    write_keys(dst,values)
  wmove=swimmer.GetAttribute('xformOp:translate')
  write_keys(wmove,[(end*j/40.,Gf.Vec3d(wx,sea-15.+1.0*math.sin(4*math.pi*j/40.),wz)) for j in range(41)])
  # This rig's wings look edge-on from the front. Face the swan away from
  # the shot camera, presenting the broad feather surfaces to the viewer.
  heading=math.degrees(math.atan2(wx-eye[0],wz-eye[2]))
  write_keys(swimmer.GetAttribute('xformOp:rotateY'),[(0,float(heading)),(end,float(heading))])
  UsdGeom.Imageable(swimmer).MakeVisible();UsdGeom.Imageable(models[1]).MakeVisible()
  for i,bird in enumerate(birds):
   UsdGeom.Imageable(bird).MakeVisible()
   size=bird.GetAttribute('xformOp:scale')
   if size and not size.GetTimeSamples():size.Set(Gf.Vec3f(1.05,1.05,1.05))
   attrs=[bird.GetAttribute('xformOp:translate'),bird.GetAttribute('xformOp:rotateY')]+[prim(stage,str(bird.GetPath())+'/Wing_'+side).GetAttribute('xformOp:rotateX:flight') for side in ('Left','Right')]
   values=[[],[],[],[]];last=None
   for j in range(161):
    t=end*j/160.;q=j/160.;a=2*math.pi*q+i*.12
    values[0].append((t,Gf.Vec3d(bx+radius*math.cos(a),alt+i*12+10*math.sin(a),bz+220*math.sin(a))))
    h=math.degrees(math.atan2(-220*math.cos(a),-radius*math.sin(a)))
    if last is not None:
     while h-last>180:h-=360
     while h-last< -180:h+=360
    last=h;values[1].append((t,float(h)))
    flap=18*math.sin(2*math.pi*8*q+i*.7);values[2].append((t,float(flap)));values[3].append((t,float(-flap)))
   for a,v in zip(attrs,values):write_keys(a,v)
  print('Past scene correction ready. Play from frame 0; the scene has not been saved.')
  print('Walking range:',round(amplitude*2),'cm; water swan:',round(wx),round(wz),'bird samples visible:',visible,'of 24; foreground materials:',len(grass))
  if not water_in_frame:print('The chosen view contains no clear water placement; widen the view to check the water swan.')
  if visible<12:print('Bird flight does not fully fit this framing; inspect from your intended wide shot.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene. Do not save.')
  raise

if __name__=='__main__':
 import omni.timeline,omni.usd
 from omni.kit.viewport.utility import get_active_viewport
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 vp=get_active_viewport()
 if not vp:raise RuntimeError('Open the shoreline viewport first.')
 apply(omni.usd.get_context().get_stage(),vp.view,vp.projection)
