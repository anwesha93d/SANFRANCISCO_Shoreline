from pxr import Usd,UsdGeom,UsdSkel,Gf,Sdf,UsdUtils
import future_sidewalk_cyclist_and_skater as riders
import future_drone_water_level_alert as alert
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone);s.Load('/World/Waterfront_Reference_Models')
w=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');keys=w.GetTimeSamples();vals=[w.Get(t) for t in keys]
survey=s.GetPrimAtPath(alert.DRONE).GetAttribute('xformOp:translate');dk=survey.GetTimeSamples();dv=[survey.Get(t) for t in dk]
alert.apply(s);riders.apply(s)
assert w.GetTimeSamples()==keys and [w.Get(t) for t in keys]==vals
assert survey.GetTimeSamples()==dk and [survey.Get(t) for t in dk]==dv
vis=UsdGeom.Imageable(s.GetPrimAtPath(alert.MARK));assert vis.ComputeVisibility(0)=='invisible' and vis.ComputeVisibility(960)=='invisible' and vis.ComputeVisibility(1000)=='inherited' and vis.ComputeVisibility(1200)=='invisible'
assert s.GetPrimAtPath(alert.MARK+'/Lettering').GetAttribute('curveVertexCounts').Get()
sample=riders.sidewalk_sampler(s)
cycl=s.GetPrimAtPath(riders.MARK+'/Cyclist');skate=s.GetPrimAtPath(riders.MARK+'/Skateboarder')
for t in range(0,1241,20):
 c=UsdGeom.XformCache(t);a=c.GetLocalToWorldTransform(cycl).ExtractTranslation();b=c.GetLocalToWorldTransform(skate).ExtractTranslation()
 assert 350<abs(a[0]-b[0])<450 and a[2]==550 and b[2]==800
 for p in (a,b):assert abs(p[1]-sample(p[0],p[2]))<9,(t,p,sample(p[0],p[2]))
 assert b[2]<1000 and a[2]<1000 # separate from the inhabited promenade
for name in ('Cyclist','Skateboarder'):
 root=riders.MARK+'/'+name+'/Asset';anim=UsdSkel.Animation(s.GetPrimAtPath(root+'/Rig/Rig/RigAction'));times=anim.GetRotationsAttr().GetTimeSamples()
 assert len(times)>200 and anim.GetRotationsAttr().Get(0)!=anim.GetRotationsAttr().Get(100)
 skeleton=UsdSkel.BindingAPI(s.GetPrimAtPath(root+'/Rig/Rig'));assert skeleton.GetAnimationSourceRel().GetTargets()==[Sdf.Path(root+'/Rig/Rig/RigAction')]
 box=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(root)).ComputeAlignedRange();assert 130<box.GetSize()[1]<250,('unexpected rider size',name,box)
for part in ('Rear_Wheel','Front_Wheel'):
 a=s.GetPrimAtPath(riders.MARK+'/Cyclist/Asset/'+part).GetAttribute('xformOp:rotateX:rolling');assert a.Get(1240)>1000
for n in ('cyclist.usdc','skater.usdc'):
 _,_,missing=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(riders.ASSETS/n)));assert not missing,missing
for mod in (alert,riders):
 try:mod.apply(s)
 except RuntimeError as e:assert 'already' in str(e)
 else:raise AssertionError('repeat guard failed')
print('PASS broad-sidewalk location and grounding, rider animation and spacing, drone alert timing, unchanged sea-level and drone paths')
