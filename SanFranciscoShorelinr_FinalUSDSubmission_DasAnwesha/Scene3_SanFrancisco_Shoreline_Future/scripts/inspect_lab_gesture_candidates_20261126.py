import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel,UsdGeom,Gf,Vt
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(path,Usd.Stage.LoadNone);s.Load('/Separate_Scientist_Podium_20261126')
root=s.GetPrimAtPath('/Separate_Scientist_Podium_20261126');rootinv=UsdGeom.XformCache(0).GetLocalToWorldTransform(root).GetInverse()
for sex in ('Male','Female'):
 person=root.GetChild('Researcher_'+sex);skelroot=next(x for x in Usd.PrimRange(person) if x.IsA(UsdSkel.Root));skel=next(x for x in Usd.PrimRange(skelroot) if x.IsA(UsdSkel.Skeleton));anim=UsdSkel.Animation(person.GetChild('StandingPose'));names={str(j).split('/')[-1]:i for i,j in enumerate(anim.GetJointsAttr().Get())}
 data=json.loads((Path(__file__).parent/'research_scientist_assets'/(sex.lower()+'_pose.json')).read_text());base=Vt.QuatfArray([Gf.Quatf(v[0],Gf.Vec3f(*v[1:])) for v in data['rotations']]);orig=anim.GetRotationsAttr().Get(0)
 def show(label):
  cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(skelroot),Usd.PrimDefaultPredicate);q=cache.GetSkelQuery(UsdSkel.Skeleton(skel));m=q.ComputeJointSkelTransforms(0);xf=UsdGeom.XformCache(0).GetLocalToWorldTransform(skel)*rootinv
  print('POSE',sex,label,*(k+':'+str(tuple(round(v,1) for v in (m[names[k]]*xf).ExtractTranslation())) for k in ('L_Hand','R_Hand','Head','R_Upperarm','R_Forearm')),flush=True)
 show('current')
 anim.GetRotationsAttr().Set(base,0);show('stored')
 for joint in ('R_Upperarm','R_Forearm','L_Upperarm','L_Forearm'):
  for axis in ('x','y','z'):
   for deg in (-60.,-30.,30.,60.):
    q=Vt.QuatfArray(base);vec={'x':Gf.Vec3d(1,0,0),'y':Gf.Vec3d(0,1,0),'z':Gf.Vec3d(0,0,1)}[axis];q[names[joint]]=q[names[joint]]*Gf.Quatf(Gf.Rotation(vec,deg).GetQuat());anim.GetRotationsAttr().Set(q,0);show(joint+'_'+axis+'_'+str(int(deg)))
 anim.GetRotationsAttr().Set(orig,0)
