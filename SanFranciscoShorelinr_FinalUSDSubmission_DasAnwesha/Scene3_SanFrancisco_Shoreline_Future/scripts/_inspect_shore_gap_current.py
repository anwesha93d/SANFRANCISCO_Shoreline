import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
print('END',stage.GetEndTimeCode())
paths=['/World/Water','/SanFrancisco_City_Backdrop','/SanFrancisco_City_Backdrop/ColoredWaterfront','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand','/SanFrancisco_City_Backdrop/ColoredWaterfront/RaisedCoastalBank','/SanFrancisco_City_Backdrop/ColoredWaterfront/CityPlacement','/Illustrative_SF_ShoreGround/SlopingShore','/World/Golden_Gate_Bridge_Connected']
for path in paths:
 p=stage.GetPrimAtPath(path)
 print('\n',path,bool(p))
 if not p:continue
 print('type',p.GetTypeName(),'visible',UsdGeom.Imageable(p).ComputeVisibility())
 print('ops',[(str(op.GetOpName()),str(op.Get())) for op in UsdGeom.Xformable(p).GetOrderedXformOps()] if UsdGeom.Xformable(p) else [])
 for t in (0,1520):
  b=UsdGeom.BBoxCache(Usd.TimeCode(t),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
  print('bounds',t,tuple(round(x,1) for x in b.GetMin()),tuple(round(x,1) for x in b.GetMax()))
 if p.IsA(UsdGeom.Mesh):
  pts=UsdGeom.Mesh(p).GetPointsAttr().Get();m=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p)
  print('points',len(pts)); print('sample world vertices',[tuple(round(x,1) for x in m.Transform(pt)) for pt in pts[:30]])
