from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade
p=Path(__file__).resolve().parent.parent/'SanFrancisco_Present.usd';s=Usd.Stage.Open(str(p),load=Usd.Stage.LoadAll)
assert s and s.GetDefaultPrim()
for name in ['/World/Water','/World/Golden_Gate_Bridge_Connected','/World/Present_Foundation/Seawall','/World/Present_Foundation/Promenade_Base','/Present_Foundation_Camera']:
 prim=s.GetPrimAtPath(name); assert prim and prim.IsActive(), name; print(name,prim.GetTypeName())
bridge=s.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected'); children=list(bridge.GetAllChildren()); print('Bridge loaded:',bridge.IsLoaded(),'children:',len(children)); assert children
assert UsdShade.MaterialBindingAPI(s.GetPrimAtPath('/World/Water')).ComputeBoundMaterial()[0]
cache=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_])
for name in ['/World/Water','/World/Present_Foundation/Seawall','/World/Present_Foundation/Promenade_Base']:
 print(name,cache.ComputeWorldBound(s.GetPrimAtPath(name)).ComputeAlignedBox())
print('Stage OK:',p)
