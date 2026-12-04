"""Validate all display inputs and verify the numbers never decrease."""
from pathlib import Path
from pxr import Usd, UsdGeom

folder=Path(__file__).resolve().parent
slow=Usd.Stage.Open(str(folder/'Sea_Level_2030_2100_Display_Slow_Reset.usdc'))
forward=Usd.Stage.Open(str(folder/'Sea_Level_2030_2100_Display_Forward_Hold.usdc'))
assert slow and forward and forward.GetEndTimeCode()==1520
checks=0
for prim in slow.Traverse():
    for attr in prim.GetAttributes():
        if not attr.GetTimeSamples(): continue
        dst=forward.GetPrimAtPath(prim.GetPath()).GetAttribute(attr.GetName())
        assert dst and all(t<=1520 for t in dst.GetTimeSamples()),str(attr.GetPath())
        for frame in range(1521):
            assert attr.Get(Usd.TimeCode(frame))==dst.Get(Usd.TimeCode(frame)),(attr.GetPath(),frame)
            checks+=1
        for frame in (1520,1521,1940):
            assert dst.Get(Usd.TimeCode(frame))==attr.Get(Usd.TimeCode(1520)),(attr.GetPath(),frame)

stage=Usd.Stage.CreateInMemory()
stage.SetTimeCodesPerSecond(60)
p=UsdGeom.Xform.Define(stage,'/Display').GetPrim()
assert p.GetReferences().AddReference(str(folder/'Sea_Level_2030_2100_Display_Forward_Hold.usdc').replace('\\','/'))
patterns={'abcdef':'0','bc':'1','abdeg':'2','abcdg':'3','bcfg':'4','acdfg':'5','acdefg':'6','abc':'7','abcdefg':'8','abcdfg':'9'}
def read(prefix, frame):
    result=''
    for i in range(4):
        visible=''
        for seg in 'abcdefg':
            prim=stage.GetPrimAtPath('/Display/%s_%s_%s'%(prefix,i,seg))
            if UsdGeom.Imageable(prim).GetVisibilityAttr().Get(frame)!='invisible': visible+=seg
        assert visible in patterns,(prefix,frame,i,visible)
        result+=patterns[visible]
    return result
last_year=2029
last_rise=-1
last_gauge=-1
last_marker_x=-1e9
last_marker_y=-1e9
for frame in range(1521):
    year=int(read('Year',frame)); rise=int(read('Rise',frame))
    gauge=stage.GetPrimAtPath('/Display/GaugeRise').GetAttribute('xformOp:scale').Get(frame)[1]
    marker=stage.GetPrimAtPath('/Display/ProjectionGraph/Current').GetAttribute('xformOp:translate').Get(frame)
    assert year>=last_year and rise>=last_rise,(frame,year,rise,last_year,last_rise)
    assert gauge>=last_gauge-1e-5 and marker[0]>=last_marker_x-1e-5 and marker[1]>=last_marker_y-1e-5,(frame,gauge,marker)
    last_year,last_rise,last_gauge,last_marker_x,last_marker_y=year,rise,gauge,marker[0],marker[1]
for frame, year, rise in [(0,'2030','0000'),(400,'2050','0183'),(660,'2063','0399'),(1400,'2100','1341'),(1520,'2100','1341'),(1940,'2100','1341')]:
    assert (read('Year',frame),read('Rise',frame))==(year,rise),(frame,read('Year',frame),read('Rise',frame))
    print('Frame',frame,'year',year,'rise',rise[:3]+'.'+rise[3],'cm')
print('PASS:',checks,'attribute values match original forward segment; year, value, gauge and marker monotonic at every frame.')
