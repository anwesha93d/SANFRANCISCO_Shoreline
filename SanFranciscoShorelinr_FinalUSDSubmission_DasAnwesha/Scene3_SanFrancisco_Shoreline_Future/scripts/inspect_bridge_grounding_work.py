import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p, load=Usd.Stage.LoadNone)
s.Load('/World/Golden_Gate_Bridge_Connected')
pur=[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]
def bounds(p,t):
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),pur,useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    return (tuple(round(v,2) for v in b.GetMin()),tuple(round(v,2) for v in b.GetMax())) if not b.IsEmpty() else None
for path in ['/World/Golden_Gate_Bridge_Connected','/World/Water','/Concept_GoldenGate_LeverLift','/SanFrancisco_City_Backdrop/ColoredWaterfront/CoastalLand']:
    p=s.GetPrimAtPath(path)
    print('\nPRIM',path, 'exists',bool(p),'loaded',p.IsLoaded() if p else None)
    if not p: continue
    print('BOUNDS 0,1520',bounds(p,0), bounds(p,1520))
    print('TRANSFORMS',[(str(o.GetOpName()),o.GetAttr().GetTimeSamples(),str(o.Get(0))) for o in UsdGeom.Xformable(p).GetOrderedXformOps()])
    print('CHILDREN',[(c.GetName(),c.GetTypeName(),bounds(c,0)) for c in p.GetChildren()])
    if path=='/World/Golden_Gate_Bridge_Connected':
      m0=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(p);m1=UsdGeom.XformCache(Usd.TimeCode(1520)).GetLocalToWorldTransform(p)
      road=s.GetPrimAtPath(path+'/road');b=UsdGeom.BBoxCache(Usd.TimeCode(0),pur,useExtentsHint=False).ComputeRelativeBound(road,p).ComputeAlignedRange();print('ROAD LOCAL',b.GetMin(),b.GetMax())
      print('WORLD M0',m0,'M1',m1)
      for x in (-1175,-640,640,1175):
       print('POSITION x',x,'0',m0.Transform(Gf.Vec3d(x,0,0)),'1520',m1.Transform(Gf.Vec3d(x,0,0)))
