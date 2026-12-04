import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\3-TierPathLight.usd'); p=s.GetPrimAtPath('/World/Body'); mesh=UsdGeom.Mesh(p); pts=mesh.GetPointsAttr().Get(); xf=UsdGeom.XformCache().GetLocalToWorldTransform(p)
pts=[xf.Transform(Gf.Vec3d(v)) for v in pts]
for i in range(7):
 sub=[v for v in pts if i*5<=v[2]<(i+1)*5]
 if sub:
  print('z range',i*5,(i+1)*5,'count',len(sub),'radius max',round(max((v[0]**2+v[1]**2)**.5 for v in sub),2),'radius avg',round(sum((v[0]**2+v[1]**2)**.5 for v in sub)/len(sub),2))
