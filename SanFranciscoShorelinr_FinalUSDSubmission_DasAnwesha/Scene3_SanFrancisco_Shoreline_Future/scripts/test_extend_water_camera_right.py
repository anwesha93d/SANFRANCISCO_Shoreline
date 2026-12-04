import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
sys.path.append(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
from pxr import Gf, Usd, UsdGeom
from extend_water_camera_right import extend_water

def fixture():
    stage=Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage,.01)
    world=UsdGeom.Xform.Define(stage,'/World')
    world.AddTranslateOp().Set(Gf.Vec3d(0,0,757.93))
    mesh=UsdGeom.Mesh.Define(stage,'/World/Water')
    mesh.CreatePointsAttr([Gf.Vec3f(x,y,z) for x in (-50,50) for y in (-50,50) for z in (-50,50)])
    mesh.CreateExtentAttr([Gf.Vec3f(-50,-50,-50),Gf.Vec3f(50,50,50)])
    tr=mesh.AddTranslateOp(); rot=mesh.AddRotateXYZOp(); scale=mesh.AddScaleOp()
    tr.Set(Gf.Vec3d(0,0,4300)); rot.Set(Gf.Vec3f(0)); scale.Set(Gf.Vec3f(120,.02,100))
    for frame,rise in zip(range(0,701,100),[0,9.144,18.288,33.528,54.864,79.248,103.632,134.112]):
        tr.Set(Gf.Vec3d(0,rise,4300),frame)
    return stage

for right in (Gf.Vec3d(1,0,0),Gf.Vec3d(-1,0,0),Gf.Vec3d(0,0,1),Gf.Vec3d(0,0,-1),Gf.Vec3d(.6,0,.8)):
    stage=fixture()
    extend_water(stage,right)
    tr=stage.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate')
    assert abs(tr.Get(700)[1]-134.112)<1e-4
    try: extend_water(stage,right)
    except RuntimeError as e: assert 'already ran' in str(e)
    else: raise AssertionError('Repeat guard failed')
    print('PASS',right)
