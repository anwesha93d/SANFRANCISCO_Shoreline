import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Gf, Sdf
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\Sea_Level_2030_2100_Display.usdc'
s=Usd.Stage.CreateInMemory();s.SetTimeCodesPerSecond(60);s.SetFramesPerSecond(60)
UsdGeom.SetStageUpAxis(s, UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(s,0.01)
p=UsdGeom.Xform.Define(s,'/Display').GetPrim(); p.GetReferences().AddReference(path)
patterns={'abcdef':'0','bc':'1','abdeg':'2','abcdg':'3','bcfg':'4','acdfg':'5','acdefg':'6','abc':'7','abcdefg':'8','abcdfg':'9'}
def text_at(prefix, frame):
    result=''
    for idx in range(4):
        visible=''
        for seg in 'abcdefg':
            prim=s.GetPrimAtPath(f'/Display/{prefix}_{idx}_{seg}')
            v=UsdGeom.Imageable(prim).GetVisibilityAttr().Get(frame)
            if v!='invisible': visible+=seg
        assert visible in patterns,(prefix,idx,frame,visible)
        result+=patterns[visible]
    return result
for frame,year,rise in [(0,'2030','0000'),(200,'2050','0183'),(350,'2065','0442'),(700,'2100','1341')]:
    actual=(text_at('Year',frame),text_at('Rise',frame))
    assert actual == (year,rise),(frame,actual)
    scale=s.GetPrimAtPath('/Display/GaugeRise').GetAttribute('xformOp:scale').Get(frame)
    print('frame',frame,'year',actual[0],'rise',actual[1][:3]+'.'+actual[1][3],'bar height',scale[1])
assert abs(s.GetPrimAtPath('/Display/GaugeRise').GetAttribute('xformOp:scale').Get(700)[1]-134.112*1.35)<1e-4
assert s.GetPrimAtPath('/Display/Labels/SourceNote').IsValid()
print('VALID: referenced asset, visibility digits, bar animation, and baseline labels')
