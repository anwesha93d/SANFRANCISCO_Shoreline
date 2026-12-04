import sys,json
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
asset=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\business-f-0002.usd'
s=Usd.Stage.Open(asset);p=next(p for p in s.Traverse() if p.IsA(UsdGeom.Mesh));m=UsdGeom.Mesh(p)
counts=m.GetFaceVertexCountsAttr().Get();uv=UsdGeom.PrimvarsAPI(p).GetPrimvar('st0');v=uv.Get();idx=uv.GetIndices();cursor=0;cent=[]
for n in counts:
 vals=[v[idx[k]] for k in range(cursor,cursor+n)];cent.append((sum(x[0] for x in vals)/n,sum(x[1] for x in vals)/n));cursor+=n
open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\casual_usd_uv_centroids.json','w').write(json.dumps(cent))
print('USD UV centroid export',len(cent))
