import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf,Gf
p=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
s=Usd.Stage.Open(p,Usd.Stage.LoadNone)
for p in ('/Floating_Rise_Thermometer_20261126','/Separate_Scientist_Podium_20261126'):s.Load(Sdf.Path(p))
cam=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')).GetCamera(0);view=cam.frustum.ComputeViewMatrix();proj=cam.frustum.ComputeProjectionMatrix()
def screen(path):
 b=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(s.GetPrimAtPath(path)).ComputeAlignedRange();lo,hi=b.GetMin(),b.GetMax();v=[]
 for x in (lo[0],hi[0]):
  for y in (lo[1],hi[1]):
   for z in (lo[2],hi[2]):
    a=Gf.Vec4d(x,y,z,1)*view*proj
    if a[3]>0:v.append((a[0]/a[3],a[1]/a[3]))
 return tuple(round(i,3) for i in (min(a[0] for a in v),max(a[0] for a in v),min(a[1] for a in v),max(a[1] for a in v)))
meter=s.GetPrimAtPath('/Floating_Rise_Thermometer_20261126');pos=meter.GetAttribute('xformOp:translate');orig=pos.Get(0)
print('PODIUM',screen('/Separate_Scientist_Podium_20261126'),flush=True)
for z in (2600,3000,3400,3650,4000,4300,4700,5100):
 pos.Set(Gf.Vec3d(orig[0],orig[1],z),0)
 print('METER_Z',z,screen('/Floating_Rise_Thermometer_20261126'),flush=True)
print('FRAMING_INSPECTED',flush=True)
