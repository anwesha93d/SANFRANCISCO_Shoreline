import os,sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdSkel,UsdGeom,UsdUtils,Sdf
key=sys.argv[1];f=os.path.join('people_assets','isaac','DH_Characters',key,key+'.usd')
l=Sdf.Layer.FindOrOpen(f);s=Usd.Stage.Open(f)
print('file',f,'up',UsdGeom.GetStageUpAxis(s),'metres',UsdGeom.GetStageMetersPerUnit(s),'fps',s.GetTimeCodesPerSecond(),'refs',l.GetExternalReferences())
for p in s.Traverse():
 if p.IsA(UsdSkel.Skeleton):
  j=p.GetAttribute('joints').Get();print('SKEL',p.GetPath(),len(j),list(j)[:12])
 elif p.IsA(UsdSkel.Animation):print('ANIM',p.GetPath())
 elif p.IsA(UsdGeom.Mesh):print('MESH',p.GetPath())
_,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(f))
print('assets',len(assets),'unresolved',list(map(str,unresolved)))
