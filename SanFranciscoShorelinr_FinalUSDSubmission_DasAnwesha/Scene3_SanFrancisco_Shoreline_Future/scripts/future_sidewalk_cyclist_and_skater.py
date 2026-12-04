"""Add a cyclist and skateboarder on the separate broad white sidewalk.

Open Future scene, playback paused. Rider animation is authored illustration,
not physics or collision simulation. Does not alter or save the scene's data.
The neighboring rider_assets folder contains licensed character assets.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel

MARK='/Future_Broad_Sidewalk_Riders_20261129'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
WATER='/World/Water'
ASSETS=Path(__file__).resolve().parent/'rider_assets'

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p

def sidewalk_sampler(stage):
 # Determine the actual sloped brick surface from the loaded sidewalk mesh.
 # NumPy is included in the Composer Python environment.
 import numpy as np
 stage.Load(Sdf.Path(SIDEWALK))
 root=need(stage,SIDEWALK);meshes=[p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Mesh)]
 if len(meshes)!=1:raise RuntimeError('The broad sidewalk mesh differs from the expected asset.')
 mesh=UsdGeom.Mesh(meshes[0]);points=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();indexes=mesh.GetFaceVertexIndicesAttr().Get()
 if not points or not counts or any(n!=3 for n in counts):raise RuntimeError('The sidewalk geometry cannot be sampled safely.')
 matrix=UsdGeom.XformCache(0).GetLocalToWorldTransform(meshes[0]);vertices=np.asarray([tuple(matrix.Transform(Gf.Vec3d(p))) for p in points],dtype=float)
 tri=vertices[np.asarray(indexes,dtype=int).reshape((-1,3))];a=tri[:,0,:];e1=tri[:,1,:]-a;e2=tri[:,2,:]-a
 den=e1[:,0]*e2[:,2]-e1[:,2]*e2[:,0];normal=np.cross(e1,e2);quality=np.abs(normal[:,1])/(np.linalg.norm(normal,axis=1)+1e-9);valid=(np.abs(den)>1e-7)&(quality>.8)
 def ray(x,z):
  mask=valid&(x>=tri[:,:,0].min(axis=1)-.01)&(x<=tri[:,:,0].max(axis=1)+.01)&(z>=tri[:,:,2].min(axis=1)-.01)&(z<=tri[:,:,2].max(axis=1)+.01)
  ids=np.nonzero(mask)[0]
  if len(ids)==0:return None
  aa=a[ids];one=e1[ids];two=e2[ids];dd=den[ids];u=((x-aa[:,0])*two[:,2]-(z-aa[:,2])*two[:,0])/dd;v=(one[:,0]*(z-aa[:,2])-one[:,2]*(x-aa[:,0]))/dd;inside=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
  heights=aa[inside,1]+u[inside]*one[inside,1]+v[inside]*two[inside,1]
  if len(heights)==0:return None
  return float(max(heights))
 def sample(x,z):
  # Tiny gaps between modeled bricks can miss a mathematical point ray.
  for dx,dz in ((0,0),(-2,0),(2,0),(0,-2),(0,2),(-5,0),(5,0),(0,-5),(0,5)):
   h=ray(x+dx,z+dz)
   if h is not None:return h
  raise RuntimeError('No sidewalk surface under route at %.1f, %.1f.'%(x,z))
 return sample

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The sidewalk riders have already been added.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 water=need(stage,WATER);wa=water.GetAttribute('xformOp:translate');keys=wa.GetTimeSamples() if wa else []
 if len(keys)<2:raise RuntimeError('The sea-level animation is missing.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 paths={'Cyclist':ASSETS/'cyclist.usdc','Skateboarder':ASSETS/'skater.usdc'};clips={}
 for name,path in paths.items():
  if not path.is_file():raise RuntimeError('Rider asset is missing: '+str(path))
  source=Usd.Stage.Open(str(path));anim=UsdSkel.Animation(source.GetPrimAtPath('/Rider/Rig/Rig/RigAction'))
  if not source or not anim or len(anim.GetRotationsAttr().GetTimeSamples())<40:raise RuntimeError('Rider animation is missing: '+name)
  clips[name]=(source,anim)
 sample=sidewalk_sampler(stage)
 # Same direction, different lanes and a 400 cm lead; both remain on the
 # broad sidewalk and away from the separate pedestrian promenade.
 specs=(('Cyclist',-850.,1000.,550.),('Skateboarder',-1250.,600.,800.))
 profiles={}
 for name,x0,x1,z in specs:
  profile=[]
  for i in range(81):
   x=x0+(x1-x0)*i/80
   if name=='Cyclist':
    back,front=sample(x-61,z),sample(x+61,z);profile.append(((back+front)/2,math.degrees(-math.atan2(front-back,122.))))
   else:profile.append((sample(x,z)-.5,0.))
  profiles[name]=profile
 before=layer.ExportToString();original=[wa.Get(t) for t in keys]
 try:
  UsdGeom.Xform.Define(stage,MARK)
  times=sorted(set([start,end]+[start+i*5 for i in range(int((end-start)//5)+1)]))
  for name,x0,x1,z in specs:
   root=UsdGeom.Xform.Define(stage,MARK+'/'+name);move=root.AddTranslateOp();heading=root.AddRotateYOp();heading.Set(90.);pitch=root.AddRotateXOp()
   actor=UsdGeom.Xform.Define(stage,MARK+'/'+name+'/Asset');actor.AddRotateXOp().Set(-90.);actor.AddScaleOp().Set(Gf.Vec3f(100,100,100));actor.GetPrim().GetReferences().AddReference(str(paths[name]).replace('\\','/'))
   target=UsdSkel.Animation(need(stage,MARK+'/'+name+'/Asset/Rig/Rig/RigAction'));source_anim=clips[name][1];rot=target.GetRotationsAttr()
   pedal=[]
   if name=='Cyclist':
    for part in ('Pedal_Left','Pedal_Right'):
     target_attr=need(stage,MARK+'/'+name+'/Asset/'+part).GetAttribute('xformOp:translate');src_attr=clips[name][0].GetPrimAtPath('/Rider/'+part).GetAttribute('xformOp:translate');pedal.append((target_attr,src_attr))
    wheel_names=('Rear_Wheel','Front_Wheel');radius=33.
   else:wheel_names=('RollingWheel_0_0','RollingWheel_0_1','RollingWheel_1_0','RollingWheel_1_1');radius=6.
   wheels=[]
   for part in wheel_names:
    xf=UsdGeom.Xformable(need(stage,MARK+'/'+name+'/Asset/'+part));wheels.append(xf.AddRotateXOp(opSuffix='rolling'))
   for t in times:
    q=(t-start)/(end-start);x=x0+(x1-x0)*q;u=q*80;j=min(79,int(u));mix=u-j;profile=profiles[name];height=profile[j][0]*(1-mix)+profile[j+1][0]*mix;slope=profile[j][1]*(1-mix)+profile[j+1][1]*mix
    move.Set(Gf.Vec3d(x,height,z),Usd.TimeCode(t));pitch.Set(float(slope),Usd.TimeCode(t))
    distance=x-x0;phase=(distance/(120. if name=='Cyclist' else 250.)*48.)%48.
    rot.Set(source_anim.GetRotationsAttr().Get(Usd.TimeCode(phase)),Usd.TimeCode(t))
    for attr,src in pedal:attr.Set(src.Get(Usd.TimeCode(phase)),Usd.TimeCode(t))
    for wheel in wheels:wheel.Set(float(math.degrees(distance/radius)),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=keys or [wa.Get(t) for t in keys]!=original:raise RuntimeError('The existing sea-level animation changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Illustrative cyclist and coasting skateboarder on the broad sidewalk; not a physics simulation.')
  print('Cyclist and skateboarder added to the broad sidewalk. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
