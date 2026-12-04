import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
path = r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path)
print('STAGE', bool(s))
for f in (0,382,700):
 c=UsdGeom.BBoxCache(Usd.TimeCode(f), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy], useExtentsHint=False)
 print('\nFRAME',f)
 for n in ['Waterfront_Reference_Models/MOVING_overlook_deck','__TierPathLight','__TierPathLight_01','__TierPathLight_02','__TierPathLight_03','__TierPathLight_04','__TierPathLight_05']:
  p=s.GetPrimAtPath('/World/'+n)
  if p:
   a=p.GetAttribute('xformOp:translate'); b=c.ComputeWorldBound(p).ComputeAlignedRange()
   print(n, 'local', a.Get(f) if a else None, 'samples', a.GetTimeSamples() if a else None, 'bounds',b)
