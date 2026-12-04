"""DEVELOPMENT ONLY: try the project's existing standing motion clips.

Not a complete preview. The research and audience interactions require
visual review and the fog still needs replacement.
"""
from pathlib import Path
from pxr import Usd,UsdGeom,UsdSkel,Sdf,Gf

PODIUM=Sdf.Path('/Separate_Scientist_Podium_20261126')
CROWD=Sdf.Path('/Waterfront_Discussion_20261126')
MARK=Sdf.Path('/Waterfront_Natural_Motion_Working_20261126')
MOTIONS={'male':'male/Motion/mobile_stand_m.usd','female':'female/Motion/corridor_idle-b_f.usd'}

def _clip(sex):
 path=Path(__file__).resolve().parent/'research_scientist_assets'/MOTIONS[sex]
 stage=Usd.Stage.Open(str(path))
 if not stage:raise RuntimeError('Cannot load motion '+str(path))
 clips=[UsdSkel.Animation(p) for p in stage.Traverse() if p.IsA(UsdSkel.Animation)]
 if len(clips)!=1:raise RuntimeError('Unexpected motion layout: '+str(path))
 clip=clips[0];attrs=[clip.GetTranslationsAttr(),clip.GetRotationsAttr(),clip.GetScalesAttr()]
 times=attrs[1].GetTimeSamples()
 if not times or any(not a.Get(0) for a in attrs):raise RuntimeError('Motion is empty: '+str(path))
 return stage,clip,attrs,times[-1]

def apply(stage):
 if not stage or stage.GetPrimAtPath(MARK):raise RuntimeError('Stage missing or development pass already applied.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select an editable root layer.')
 podium=stage.GetPrimAtPath(PODIUM)
 if not podium or not stage.GetPrimAtPath(CROWD):raise RuntimeError('The podium and audience are required.')
 clips={sex:_clip(sex) for sex in ('male','female')};people=[]
 for group,name,pose,sex in ((PODIUM,'Researcher_Male','StandingPose','male'),(PODIUM,'Researcher_Female','StandingPose','female'),(CROWD,'Observer_Male','Pose','male'),(CROWD,'Observer_Female','Pose','female')):
  p=stage.GetPrimAtPath(group.AppendChild(name));a=UsdSkel.Animation(stage.GetPrimAtPath(group.AppendPath(name+'/'+pose)))
  if not p or not a or a.GetJointsAttr().Get()!=clips[sex][1].GetJointsAttr().Get():raise RuntimeError('Motion does not match character '+name)
  people.append((p,a,sex))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  UsdGeom.Xformable(podium).AddRotateYOp(opSuffix='workFacingWaterfront').Set(180.)
  for n,(person,anim,sex) in enumerate(people):
   if n<2:
    a=person.GetAttribute('xformOp:translate');v=a.Get();a.Set(type(v)(v[0]+70.,v[1],v[2]-(30. if n==1 else 0.)))
   src=clips[sex][2];duration=clips[sex][3]
   dest=[anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()]
   for t in range(0,1241,4):
    # Reverse the standing clip at each end to avoid a discontinuous reset.
    u=t%(2*duration);u=u if u<=duration else 2*duration-u
    for a,b in zip(dest,src):a.Set(b.Get(Usd.TimeCode(u)),Usd.TimeCode(t))
   if n>=2:
    rot=person.GetAttribute('xformOp:rotateY')
    for t in range(0,1241,40):
     # Slow changes in heading let observers alternate their attention.
     import math
     rot.Set(180.+(14. if n==2 else -14.)*math.sin(2*math.pi*t/480.+(n-2)),Usd.TimeCode(t))
  print('WORK IN PROGRESS: original standing clips applied to character rigs; scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Rollback failed; do not save.')
  raise
 return before
