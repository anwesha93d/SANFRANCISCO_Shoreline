import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
base = 'C:/Users/anwes/OneDrive/Desktop/SanFranciscoShoreline/Scene3_SanFrancisco_Shoreline_Future/assets/'
for name in ['Rigged_Sci-Fi_Lift_-_Mobile_Platform_-_Elevator(1).usdz', 'Sci-fi_Mega_Lift_Revamped.usdz']:
    s=Usd.Stage.Open(base+name)
    if not s:
        print('FAILED',name)
        continue
    print('\nASSET',name,'units',UsdGeom.GetStageMetersPerUnit(s),'up',UsdGeom.GetStageUpAxis(s),'start',s.GetStartTimeCode(),'end',s.GetEndTimeCode(),'fps',s.GetTimeCodesPerSecond(),'default',s.GetDefaultPrim())
    prims=list(s.Traverse())
    print('PRIMS',len(prims),'first',[(str(p.GetPath()),p.GetTypeName()) for p in prims[:25]])
    animated=[]
    for p in prims:
        for a in p.GetAttributes():
            times=a.GetTimeSamples()
            if times:
                animated.append((str(p.GetPath()),a.GetName(),len(times),times[0],times[-1]))
    print('ANIMATED',len(animated),animated[:50])
    cache=UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
    for p in s.GetPseudoRoot().GetChildren():
        b=cache.ComputeWorldBound(p).ComputeAlignedRange()
        if not b.IsEmpty(): print('BOUNDS',str(p.GetPath()),'min',b.GetMin(),'max',b.GetMax())
