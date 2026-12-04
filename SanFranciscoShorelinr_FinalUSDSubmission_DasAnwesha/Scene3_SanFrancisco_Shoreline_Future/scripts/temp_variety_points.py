import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import install_waterfront_pedestrians as m
for sex,file in m.ASSETS.items():
 s=Usd.Stage.Open(str(file));p=next(p for p in s.Traverse() if p.IsA(UsdGeom.Mesh));me=UsdGeom.Mesh(p); pts=me.GetPointsAttr().Get(); xf=UsdGeom.XformCache().GetLocalToWorldTransform(p)
 print(sex, 'world bounds',UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render']).ComputeWorldBound(p).ComputeAlignedRange(), 'matrix',xf)
 print('pts',pts[:3], 'uv',[(v.GetPrimvarName(),v.GetInterpolation(),len(v.Get())) for v in UsdGeom.PrimvarsAPI(p).GetPrimvars() if v.Get() is not None])
