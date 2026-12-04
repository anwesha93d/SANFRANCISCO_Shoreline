exec(open('temp_uniform_compat.py').read().split('for sex,dir')[0])
for sex,dir in [('male','Uniform_M_0001'),('female','Uniform_F_0001')]:
 orig=Usd.Stage.Open(str(m.ASSETS[sex]));new=Usd.Stage.Open(str(base/dir/(dir.lower()+'.usd')))
 a=next(UsdSkel.Skeleton(p) for p in orig.Traverse() if p.IsA(UsdSkel.Skeleton));b=next(UsdSkel.Skeleton(p) for p in new.Traverse() if p.IsA(UsdSkel.Skeleton))
 amap=dict(zip(a.GetJointsAttr().Get(),a.GetRestTransformsAttr().Get())); bmap=dict(zip(b.GetJointsAttr().Get(),b.GetRestTransformsAttr().Get()))
 for n in ('Hip','Pelvis','L_Thigh','L_Calf','L_Foot','R_Thigh','R_Calf','R_Foot','Waist','Spine01','L_Upperarm','R_Upperarm','Head'):
  key=next((k for k in amap if k.split('/')[-1]==n and k in bmap),None)
  if key:
   a1=amap[key];b1=bmap[key];at,aq,asc=UsdSkel.DecomposeTransform(a1);bt,bq,bsc=UsdSkel.DecomposeTransform(b1)
   print(sex,n,'at',at,'bt',bt,'aq',aq,'bq',bq)
