import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, UsdShade
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\San_Francisco_California_USA.usdz'
s=Usd.Stage.Open(path)
print('stage',s,'default',s.GetDefaultPrim(),'up',UsdGeom.GetStageUpAxis(s))
for p in s.Traverse():
  if p.IsA(UsdGeom.Mesh):
    m=UsdGeom.Mesh(p); c=m.GetFaceVertexCountsAttr().Get() or []; points=m.GetPointsAttr().Get() or []
    bbox=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(p).ComputeAlignedRange()
    material=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
    attrs=[str(a.GetName()) for a in p.GetAttributes() if str(a.GetName()).startswith('primvars:')]
    print('MESH',p.GetPath(),'faces',len(c),'points',len(points),'BBOX',bbox.GetMin(),bbox.GetMax(),'MATERIAL',material.GetPath() if material else '-', 'ATTRS',attrs)
  elif p.IsA(UsdShade.Material):
    print('MATERIAL',p.GetPath())
  elif p.IsA(UsdShade.Shader):
    print('SHADER',p.GetPath(),p.GetAttribute('info:id').Get())
