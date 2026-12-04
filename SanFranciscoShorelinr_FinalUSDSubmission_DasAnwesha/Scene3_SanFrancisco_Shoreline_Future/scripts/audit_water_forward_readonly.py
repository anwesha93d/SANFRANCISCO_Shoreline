"""Read-only audit of saved water keys and the proposed slowed display."""
import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom

scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
display=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\Sea_Level_2030_2100_Display_Slow_Reset.usdc'
s=Usd.Stage.Open(scene, Usd.Stage.LoadNone)
assert s, 'Saved stage unavailable'
a=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
times=a.GetTimeSamples()
print('SAVED water samples:',times)
print('SAVED water Y values:',[(t,round(a.Get(t)[1],4)) for t in times])
end=1400 if 1400.0 in times else 700
values=[a.Get(t)[1] for t in range(end+1)]
decrease=[(i,values[i-1],values[i]) for i in range(1,len(values)) if values[i]+1e-5<values[i-1]]
print('SAVED forward decreases count:',len(decrease))
if decrease: print('FIRST decrease:',decrease[0])
ref=s.GetPrimAtPath('/World/Waterfront_Reference_Models')
if ref:
    ref.Load()
    deck=s.GetPrimAtPath('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
    if deck:
        deck_values=[UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(deck).ExtractTranslation()[1] for t in range(end+1)]
        deck_decrease=[i for i in range(1,len(deck_values)) if deck_values[i]+1e-5<deck_values[i-1]]
        delta_error=max(abs((deck_values[i]-deck_values[0])-(values[i]-values[0])) for i in range(end+1))
        print('DECK forward decreases:',len(deck_decrease),'maximum water/deck delta mismatch:',delta_error)
d=Usd.Stage.Open(display)
assert d and d.GetDefaultPrim(), 'Retimed display asset unavailable'
base=d.GetDefaultPrim().GetPath()
patterns={'abcdef':'0','bc':'1','abdeg':'2','abcdg':'3','bcfg':'4','acdfg':'5','acdefg':'6','abc':'7','abcdefg':'8','abcdfg':'9'}
def number(prefix, frame):
    out=''
    for idx in range(4):
        segments=''
        for seg in 'abcdefg':
            p=d.GetPrimAtPath(base.AppendChild(f'{prefix}_{idx}_{seg}'))
            if UsdGeom.Imageable(p).GetVisibilityAttr().Get(frame)!='invisible': segments+=seg
        out+=patterns[segments]
    return int(out)
years=[]; rises=[]
for t in range(1521):
    years.append(number('Year', t)); rises.append(number('Rise', t))
back_year=[t for t in range(1,len(years)) if years[t]<years[t-1]]
back_rise=[t for t in range(1,len(rises)) if rises[t]<rises[t-1]]
print('DISPLAY forward falling year frames:',len(back_year),'falling rise frames:',len(back_rise))
for t in (0,400,600,660,680,700,800,1400,1465,1520,1742,1940):
    print('DISPLAY frame',t,'year',number('Year',t),'rise cm',number('Rise',t)/10)
print('READ ONLY audit complete')
