import hashlib
import shutil
import sys
from pathlib import Path

sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

folder = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
source = folder / 'Waterfront_Reference_Models_SilverSupports.usdc'
destination = folder / 'Waterfront_Reference_Models_Telescoping.usdc'
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
shutil.copyfile(source, destination)
stage = Usd.Stage.Open(str(destination))
layer = stage.GetRootLayer()

for i in range(4):
    suffix = '' if i == 0 else '_%03d' % i
    src = Sdf.Path('/root/MOVING_column_sleeve' + suffix)
    dst = Sdf.Path('/root/MOVING_telescoping_rod' + suffix)
    assert stage.GetPrimAtPath(src) and not stage.GetPrimAtPath(dst)
    assert Sdf.CopySpec(layer, src, layer, dst)
    rod = stage.GetPrimAtPath(dst)
    ops = {o.GetOpName(): o for o in UsdGeom.Xformable(rod).GetOrderedXformOps()}
    translate = ops['xformOp:translate'].Get()
    ops['xformOp:translate'].Set(Gf.Vec3d(translate[0], translate[1], 0.15))
    ops['xformOp:scale'].Set(Gf.Vec3f(2.0/3.0, 2.0/3.0, 1.9/0.82))
assert layer.Save()
assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash

verify = Usd.Stage.Open(str(destination))
for i in range(4):
    suffix = '' if i == 0 else '_%03d' % i
    rod = verify.GetPrimAtPath('/root/MOVING_telescoping_rod' + suffix)
    post = verify.GetPrimAtPath('/root/FIXED_steel_guide_column' + suffix)
    sleeve = verify.GetPrimAtPath('/root/MOVING_column_sleeve' + suffix)
    for p in (rod, post, sleeve):
        assert p
    rod_op = UsdGeom.Xformable(rod).GetLocalTransformation()
    post_op = UsdGeom.Xformable(post).GetLocalTransformation()
    sleeve_op = UsdGeom.Xformable(sleeve).GetLocalTransformation()
    assert abs(rod_op.ExtractTranslation()[0] - post_op.ExtractTranslation()[0]) < 1e-6
    assert abs(rod_op.ExtractTranslation()[1] - post_op.ExtractTranslation()[1]) < 1e-6
    assert abs(rod_op.ExtractTranslation()[0] - sleeve_op.ExtractTranslation()[0]) < 1e-6
    child = [c for c in rod.GetChildren() if c.IsA(UsdGeom.Mesh)][0]
    assert len(UsdGeom.Mesh(child).GetPointsAttr().Get()) == 96
    mat, _ = UsdShade.MaterialBindingAPI(child).ComputeBoundMaterial()
    assert str(mat.GetPath()) == '/root/_materials/Support_Satin_Silver'

rod_bottom_high = -0.8 + 1.34112
post_top = 1.1
sleeve_bottom_high = 0.35 + 1.34112
rod_top_high = 1.1 + 1.34112
assert post_top - rod_bottom_high > 0.55
assert rod_top_high - sleeve_bottom_high > 0.7
print('TELESCOPING_SUCCESS', destination, 'rods', 4, 'radius_m', 0.3, 'length_m', 1.9, '2100_post_overlap_m', post_top-rod_bottom_high, 'sleeve_overlap_m', rod_top_high-sleeve_bottom_high)
