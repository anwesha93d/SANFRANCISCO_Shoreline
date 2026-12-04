import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,UsdShade
import json
p=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd'
s=Usd.Stage.Open(p)
for p in s.Traverse():
 if p.IsA(UsdGeom.Mesh):
  m=UsdGeom.Mesh(p);print('MESH',p.GetPath(),len(m.GetFaceVertexCountsAttr().Get()))
  uv=UsdGeom.PrimvarsAPI(p).GetPrimvar('st0'); vals=uv.Get(); ix=uv.GetIndices(); counts=m.GetFaceVertexCountsAttr().Get();k=0;selected=[]
  def good(v):
   x,y=v[0],1-v[1]
   return (.03<x<.53 and .68<y<.97) or (.57<x<.73 and .40<y<.98) or (.89<x<.985 and .37<y<.65)
  for i,n in enumerate(counts):
   if all(good(vals[ix[k+j]]) for j in range(n)):selected.append(i)
   k+=n
  b=json.load(open('male_jacket_indices.json'));print('COMPARISON',len(selected),len(b),len(set(selected)^set(b)))
  for u in UsdGeom.PrimvarsAPI(p).GetPrimvars():
   if 'st' in u.GetPrimvarName(): print('UV',u.GetPrimvarName(),u.GetInterpolation(),len(u.Get()),len(u.GetIndices()) if u.IsIndexed() else None)
  mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0];print('MAT',mat.GetPath() if mat else None)
  for q in Usd.PrimRange(mat.GetPrim()):print('CHILD',q.GetPath(),[a.GetName() for a in q.GetAttributes() if 'diffuse' in a.GetName()])
