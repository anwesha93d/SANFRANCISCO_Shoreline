"""DEVELOPMENT ONLY: animated people on the existing preview stage.

Requires visual approval of animation and placement; not a finished preview.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel,Vt

PODIUM=Sdf.Path('/Separate_Scientist_Podium_20261126')
CROWD=Sdf.Path('/Waterfront_Discussion_20261126')
MARK=Sdf.Path('/Waterfront_Character_Working_20261126')

def apply(stage):
 if not stage or stage.GetPrimAtPath(MARK):raise RuntimeError('Stage missing or development pass already applied.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select an editable root layer.')
 podium=stage.GetPrimAtPath(PODIUM)
 if not podium or not stage.GetPrimAtPath(CROWD):raise RuntimeError('The previously installed podium and audience are required.')
 people=[]
 for group,name,pose in ((PODIUM,'Researcher_Male','StandingPose'),(PODIUM,'Researcher_Female','StandingPose'),(CROWD,'Observer_Male','Pose'),(CROWD,'Observer_Female','Pose')):
  p=stage.GetPrimAtPath(group.AppendChild(name));a=UsdSkel.Animation(stage.GetPrimAtPath(group.AppendPath(name+'/'+pose)))
  if not p or not a:raise RuntimeError('Missing person or skeleton animation: '+name)
  joints=a.GetJointsAttr().Get();base=a.GetRotationsAttr().Get();index={str(j).split('/')[-1]:i for i,j in enumerate(joints)}
  if not base or any(x not in index for x in ('Head','R_Upperarm','R_Forearm')):raise RuntimeError('Unexpected rig: '+name)
  people.append((p,a,base,index))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  # Turn the entire station as a unit, so the researchers and their desk face
  # the waterfront instead of leaving the desk behind them.
  xf=UsdGeom.Xformable(podium)
  xf.AddRotateYOp(opSuffix='workFacingWaterfront').Set(180.)
  for n,(person,anim,base,idx) in enumerate(people):
   if n<2:
    p=person.GetAttribute('xformOp:translate');v=p.Get();p.Set(type(v)(v[0]+75.,v[1],v[2]-(35. if n==1 else 0.)))
   for t in range(0,1241,20):
    phase=2*math.pi*t/240.0+n*1.15
    # Anatomical motion is modest and cycles while the stage plays.
    rotations=Vt.QuatfArray(base)
    motions=[('R_Upperarm',Gf.Vec3d(1,0,0),(30.+9.*math.sin(phase)) if n<2 else (9.+10.*max(0.,math.sin(phase)))),
             ('R_Forearm',Gf.Vec3d(1,0,0),(12.+6.*math.sin(phase+.5)) if n<2 else (4.+7.*math.sin(phase+.5))),
             ('Head',Gf.Vec3d(0,1,0),7.*math.sin(phase*.5+n))]
    for name,axis,angle in motions:
     i=idx[name];rotations[i]=base[i]*Gf.Quatf(Gf.Rotation(axis,angle).GetQuat())
    anim.GetRotationsAttr().Set(rotations,Usd.TimeCode(t))
   if n>=2:
    rot=person.GetAttribute('xformOp:rotateY')
    if not rot:raise RuntimeError('Observer heading is unavailable.')
    for t in range(0,1241,20):rot.Set(180.+(18. if n==2 else -18.)*math.sin(2*math.pi*t/360.+(n-2)*1.5),Usd.TimeCode(t))
  print('PARTIAL DEVELOPMENT PASS: animated work and discussion gestures; visual QA not yet performed; scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Rollback failed; do not save.')
  raise
 return before
