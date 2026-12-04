"""Verify readout, graph and gauge on a composed 60-timecode stage."""
from pathlib import Path
from pxr import Usd, UsdGeom, Gf
folder = Path(__file__).resolve().parent
old_path = folder/'Sea_Level_2030_2100_Display_Graph.usdc'
new_path = folder/'Sea_Level_2030_2100_Display_Slow_Reset.usdc'
old = Usd.Stage.Open(str(old_path))
s = Usd.Stage.CreateInMemory()
s.SetTimeCodesPerSecond(60)
UsdGeom.SetStageUpAxis(s, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(s, .01)
p = UsdGeom.Xform.Define(s, '/Display').GetPrim()
assert p.GetReferences().AddReference(str(new_path).replace('\\','/'))
patterns={'abcdef':'0','bc':'1','abdeg':'2','abcdg':'3','bcfg':'4','acdfg':'5','acdefg':'6','abc':'7','abcdefg':'8','abcdfg':'9'}
def text_at(prefix, frame):
    result=''
    for idx in range(4):
        visible=''
        for seg in 'abcdefg':
            image=UsdGeom.Imageable(s.GetPrimAtPath(f'/Display/{prefix}_{idx}_{seg}'))
            if image.GetVisibilityAttr().Get(frame) != 'invisible': visible+=seg
        assert visible in patterns,(prefix,idx,frame,visible)
        result+=patterns[visible]
    return result
def mapped(frame):
    if frame <= 1400: return frame/2.0
    if frame <= 1520: return 700.0
    return 700.0*(1940-frame)/420.0
expected = [(0,'2030','0000'),(400,'2050','0183'),(1400,'2100','1341'),(1520,'2100','1341'),(1730,'2065','0442'),(1940,'2030','0000')]
for frame,year,rise in expected:
    actual=(text_at('Year',frame),text_at('Rise',frame))
    assert actual==(year,rise),(frame,actual)
    print('frame',frame,'year',year,'rise',rise[:3]+'.'+rise[3])
checks=0
root=old.GetDefaultPrim().GetPath().pathString
for prim in old.Traverse():
    for attr in prim.GetAttributes():
        if not attr.GetTimeSamples(): continue
        dst='/Display'+prim.GetPath().pathString[len(root):]
        out=s.GetPrimAtPath(dst).GetAttribute(attr.GetName())
        assert out, dst
        for frame in range(1941):
            a,b=attr.Get(Usd.TimeCode(mapped(frame))),out.Get(Usd.TimeCode(frame))
            assert a==b,(attr.GetPath(),frame,a,b)
            checks+=1
print('PASS:', checks, 'attribute values match original mapping at all integer frames.')
