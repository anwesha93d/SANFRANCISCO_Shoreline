import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path, Usd.Stage.LoadNone)
print('ROOT:',stage.GetRootLayer().identifier)
print('TCPS:',stage.GetTimeCodesPerSecond(),'METERS/UNIT:',UsdGeom.GetStageMetersPerUnit(stage),'UP:',UsdGeom.GetStageUpAxis(stage))
terms=('cesium','tiles','golden','bridge','waterfront','transamerica','coast','city','skyline','shore','terrain','photorealistic','google')
for prim in stage.TraverseAll():
    text=str(prim.GetPath()).lower()
    if not any(s in text for s in terms): continue
    if prim.GetPath().pathString.count('/')>2: continue
    print('\nPRIM',prim.GetPath(),'TYPE',prim.GetTypeName(),'ACTIVE',prim.IsActive(),'LOADED',prim.IsLoaded())
    image=UsdGeom.Imageable(prim)
    if image: print('VISIBILITY',image.ComputeVisibility())
    print('PAYLOAD',prim.GetMetadata('payload'),'REFERENCE',prim.GetMetadata('references'))
    for a in prim.GetAttributes():
        name=str(a.GetName())
        if any(t in name.lower() for t in ('url','source','id','longitude','latitude','height','visibility','asset','xformop:translate','xformop:scale')):
            v=a.Get()
            if v is not None: print('ATTR',name,repr(v))
    try:
        prim.Load()
        box=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(prim).ComputeAlignedRange()
        if not box.IsEmpty(): print('WORLD BOUNDS',box.GetMin(),box.GetMax())
    except Exception as e: print('ERROR',str(e)[:300])
