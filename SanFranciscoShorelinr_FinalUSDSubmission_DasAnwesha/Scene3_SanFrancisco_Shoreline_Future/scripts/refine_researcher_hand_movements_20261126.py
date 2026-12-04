"""Refine the existing staged gestures on the currently open waterfront scene.

Requires the previous lab conversation pass. Preserves the dialogue-like head
animation and all non-arm scene content. Does not save the scene or play audio.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdSkel,Vt

P=Sdf.Path('/Separate_Scientist_Podium_20261126')
PRIOR=P.AppendPath('Holographic_Research_20261126/Conversation_And_Scan_20261126')
MARK=P.AppendChild('Hand_Gesture_Refinement_20261126')

def rot(axis,degrees):return Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),float(degrees)).GetQuat())
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def amount(t,begin,up,down,end):
 p=t%720.
 if p<begin or p>=end:return 0.
 if p<up:return smooth((p-begin)/(up-begin))
 if p<down:return 1.
 return 1.-smooth((p-down)/(end-down))
def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+str(path))
 return p
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The hand refinement is already applied.')
 req(s,PRIOR);start=float(s.GetStartTimeCode());end=float(s.GetEndTimeCode())
 if not math.isfinite(start+end) or end<=start:raise RuntimeError('Unexpected timeline range.')
 actors=[]
 for sex in ('Male','Female'):
  person=req(s,P.AppendChild('Researcher_'+sex));anim=UsdSkel.Animation(req(s,person.GetPath().AppendChild('StandingPose')));joints=anim.GetJointsAttr().Get();names={str(j).split('/')[-1]:i for i,j in enumerate(joints)};side='R' if sex=='Male' else 'L'
  if any(side+'_'+n not in names for n in ('Upperarm','Forearm','Hand','Index3')):raise RuntimeError('Unexpected researcher hand rig: '+sex)
  a=anim.GetRotationsAttr();times=a.GetTimeSamples()
  if len(times)<10 or times[0]>start or times[-1]<end or len(times)>10000:raise RuntimeError('Researcher animation timing differs from expected: '+sex)
  snapshots=[Vt.QuatfArray(a.Get(Usd.TimeCode(t))) for t in times]
  if any(len(q)!=len(joints) for q in snapshots):raise RuntimeError('Researcher joint data is incomplete: '+sex)
  actors.append((sex,a,names,times,snapshots))
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(s,MARK)
  for sex,a,ids,times,snapshots in actors:
   male=sex=='Male';side='R' if male else 'L';upper=ids[side+'_Upperarm'];elbow=ids[side+'_Forearm'];wrist=ids[side+'_Hand']
   for t,q in zip(times,snapshots):
    g=amount(t-start,40,150,235,330) if male else amount(t-start,370,465,545,650)
    # Reverse the old exaggerated gesture, then replace it with a lower,
    # softer reach; only the arm and wrist joints are changed.
    q[upper]=q[upper]*rot((0,0,1),(10 if male else -50)*g)*rot((1,0,0),(-72 if male else -35)*g)
    q[upper]=q[upper]*rot((1,0,0),(45 if male else 35)*g)*rot((0,0,1),(-30 if male else 50)*g)
    q[elbow]=q[elbow]*rot((1,0,0),(-12 if male else 30)*g)*rot((1,0,0),(40 if male else -40)*g)
    if male:q[wrist]=q[wrist]*rot((1,0,0),-25*g)*rot((0,0,1),15*g)
    else:q[wrist]=q[wrist]*rot((0,1,0),-12*g)*rot((0,0,1),15*g)
    a.Set(q,Usd.TimeCode(t))
  print('Researcher arm and wrist refinement applied. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
