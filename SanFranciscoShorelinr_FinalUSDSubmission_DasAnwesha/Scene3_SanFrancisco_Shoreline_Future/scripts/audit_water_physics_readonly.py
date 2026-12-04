"""Read-only audit of the saved waterfront stage; does not save or edit it."""
import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd

path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
stage=Usd.Stage.Open(path, Usd.Stage.LoadNone)
if not stage:
    raise RuntimeError('Cannot open saved stage')
print('stage', stage.GetRootLayer().identifier)
water=stage.GetPrimAtPath('/World/Water')
print('water',bool(water),'type',water.GetTypeName(),'schemas',water.GetAppliedSchemas(),'payload_loaded',water.IsLoaded())
for a in water.GetAttributes():
    n=str(a.GetName())
    if n.startswith('xformOp:') or any(x in n.lower() for x in ('physics','mass','fluid','velocity','collision')):
        print('water attr',n,'default',a.Get(),'samples',a.GetTimeSamples())
print('water relationships',[(str(r.GetName()),[str(x) for x in r.GetTargets()]) for r in water.GetRelationships()])
print('physics-like stage prims and APIs:')
for p in stage.TraverseAll():
    schemas=p.GetAppliedSchemas()
    t=str(p.GetTypeName())
    if any(k in (t+' '+str(schemas)).lower() for k in ('physics','physx','particle','fluid')):
        print(p.GetPath(),'type',t,'schemas',schemas,'active',p.IsActive(),'loaded',p.IsLoaded())
