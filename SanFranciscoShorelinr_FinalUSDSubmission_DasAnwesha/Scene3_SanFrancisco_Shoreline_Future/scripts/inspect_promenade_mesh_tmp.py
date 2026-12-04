exec(open('inspect_routes_tmp.py',encoding='utf8').read().split('for x in ref.GetChildren():')[0])
p=s.GetPrimAtPath('/World/Waterfront_Reference_Models/FIXED_curved_promenade/Curved_paving_mesh'); print('type',p.GetTypeName(),list(p.GetChildren())); m=UsdGeom.Mesh(p)
pts=m.GetPointsAttr().Get(); counts=m.GetFaceVertexCountsAttr().Get(); ids=m.GetFaceVertexIndicesAttr().Get()
xf=UsdGeom.XformCache(0).GetLocalToWorldTransform(m.GetPrim())
print('face counts',list(counts)); print('vertices',len(pts))
for i,p in enumerate(pts):
 q=xf.Transform(Gf.Vec3d(p)); print(i,tuple(round(v,2) for v in q))
print('faceindices',list(ids))
