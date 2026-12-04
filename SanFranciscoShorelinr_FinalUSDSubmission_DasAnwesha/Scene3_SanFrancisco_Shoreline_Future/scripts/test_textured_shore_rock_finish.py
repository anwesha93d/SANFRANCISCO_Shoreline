from pxr import Usd,Sdf,UsdGeom,UsdShade
import textured_shore_rock_finish as m
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
s.Load(Sdf.Path('/World/Waterfront_Reference_Models'))
for path in m.SOURCES: s.Load(path)
before=s.GetRootLayer().ExportToString()
plan=m.preflight(s);m.apply(s,plan)
s.Load(m.ROCKS)
cache=UsdGeom.BBoxCache(0,[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy],useExtentsHint=False)
for name in ['Rock_00','Rock_01','Rock_16']:
    rock=s.GetPrimAtPath(m.ROCKS.AppendChild(name)); b=cache.ComputeWorldBound(rock).ComputeAlignedRange()
    print(name,'children',len(rock.GetChildren()),'bounds',b)
    assert not b.IsEmpty() and b.GetMax()[1] < 138 and b.GetMin()[1] < 60
    assert len(rock.GetChildren())>0
    meshes=[p for p in Usd.PrimRange(rock) if p.IsA(UsdGeom.Mesh)]
    assert meshes
    bound=[UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0] for mesh in meshes]
    print(name,'meshes',len(meshes),'bound materials',sum(bool(material) for material in bound))
    assert any(bound)
m.rollback(s,plan)
assert s.GetRootLayer().ExportToString()==before
print('PASS: composition, placement and exact rollback')
