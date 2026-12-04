import sys,collections
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom
asset=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\San_Francisco_California_USA.usdz'
scene=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(asset)
print('CITY STAGE',bool(s),'root',s.GetDefaultPrim().GetPath(),'up',UsdGeom.GetStageUpAxis(s),'meters/unit',UsdGeom.GetStageMetersPerUnit(s))
cnt=collections.Counter(); points=0;tri=0
for p in s.Traverse():
    cnt[p.GetTypeName()]+=1
    if p.IsA(UsdGeom.Mesh):
        m=UsdGeom.Mesh(p); pts=m.GetPointsAttr().Get(); counts=m.GetFaceVertexCountsAttr().Get();points+=len(pts) if pts else 0;tri+=sum(int(c)-2 for c in counts) if counts else 0
    if p.GetPath().pathString.count('/') <= 3:
        print('PRIM',p.GetPath(),p.GetTypeName(),'visible',UsdGeom.Imageable(p).ComputeVisibility() if UsdGeom.Imageable(p) else 'n/a')
print('COUNTS',dict(cnt),'POINTS',points,'TRIANGLES',tri)
b=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(s.GetDefaultPrim()).ComputeAlignedRange()
print('CITY BOUNDS',b.GetMin(),b.GetMax())
scene=Usd.Stage.Open(scene, Usd.Stage.LoadNone)
for p in scene.TraverseAll():
    for key in ('payload','references'):
        value=p.GetMetadata(key)
        if value and 'San_Francisco_California_USA' in str(value): print('CITY ALREADY PRESENT',p.GetPath(),key,str(value),'active',p.IsActive())
