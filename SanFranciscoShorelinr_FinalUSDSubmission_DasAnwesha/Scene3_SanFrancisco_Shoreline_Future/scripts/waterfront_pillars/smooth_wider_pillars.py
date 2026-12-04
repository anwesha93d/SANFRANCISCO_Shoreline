import hashlib
import math
import shutil
import sys
from pathlib import Path

sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Usd, UsdGeom

source = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_WiderPillars.usdc')
dest = source.with_name('Waterfront_Reference_Models_SmoothWiderPillars.usdc')
prefixes = ('FIXED_steel_guide_column', 'FIXED_column_detail_ring', 'MOVING_column_sleeve', 'MOVING_upper_collar', 'MOVING_lower_collar')
before = hashlib.sha256(source.read_bytes()).hexdigest()
shutil.copyfile(source, dest)
stage = Usd.Stage.Open(str(dest))
count = 0
N = 48
for prim in stage.Traverse():
    if not any(prim.GetName() == n or prim.GetName().startswith(n + '_') for n in prefixes):
        continue
    children = [p for p in prim.GetChildren() if p.IsA(UsdGeom.Mesh)]
    assert len(children) == 1
    mesh = UsdGeom.Mesh(children[0])
    old_points = mesh.GetPointsAttr().Get()
    assert len(old_points) == 24
    radius = max(max(abs(p[0]), abs(p[1])) for p in old_points)
    zmin = min(p[2] for p in old_points)
    zmax = max(p[2] for p in old_points)
    points = []
    for i in range(N):
        a = 2 * math.pi * i / N
        x, y = radius * math.sin(a), radius * math.cos(a)
        points.extend((Gf.Vec3f(x, y, zmin), Gf.Vec3f(x, y, zmax)))
    counts, indices, normals, uv = [], [], [], []
    for i in range(N):
        j = (i + 1) % N
        counts.append(4)
        indices.extend((2*i, 2*i+1, 2*j+1, 2*j))
        a, b = 2*math.pi*i/N, 2*math.pi*j/N
        ni = Gf.Vec3f(math.sin(a), math.cos(a), 0)
        nj = Gf.Vec3f(math.sin(b), math.cos(b), 0)
        normals.extend((ni, ni, nj, nj))
        uv.extend((Gf.Vec2f(i/N, 0), Gf.Vec2f(i/N, 1), Gf.Vec2f((i+1)/N, 1), Gf.Vec2f((i+1)/N, 0)))
    for top in (True, False):
        seq = list(reversed(range(N))) if top else list(range(N))
        counts.append(N)
        indices.extend(2*i + (1 if top else 0) for i in seq)
        normals.extend([Gf.Vec3f(0, 0, 1 if top else -1)] * N)
        uv.extend(Gf.Vec2f(0.5 + 0.5*math.sin(2*math.pi*i/N), 0.5 + 0.5*math.cos(2*math.pi*i/N)) for i in seq)
    assert len(indices) == len(normals) == len(uv) == 288
    mesh.GetPointsAttr().Set(points)
    mesh.GetFaceVertexCountsAttr().Set(counts)
    mesh.GetFaceVertexIndicesAttr().Set(indices)
    mesh.GetNormalsAttr().Set(normals)
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)
    st = UsdGeom.PrimvarsAPI(children[0]).GetPrimvar('st')
    assert st and st.GetInterpolation() == UsdGeom.Tokens.faceVarying
    st.Set(uv)
    st.SetIndices(list(range(len(uv))))
    count += 1
assert count == 28
assert stage.GetRootLayer().Save()
assert hashlib.sha256(source.read_bytes()).hexdigest() == before
check = Usd.Stage.Open(str(dest))
verified = 0
for p in check.Traverse():
    if not any(p.GetName() == n or p.GetName().startswith(n + '_') for n in prefixes):
        continue
    m = UsdGeom.Mesh([c for c in p.GetChildren() if c.IsA(UsdGeom.Mesh)][0])
    assert len(m.GetPointsAttr().Get()) == 96
    assert len(m.GetFaceVertexCountsAttr().Get()) == 50
    assert len(m.GetFaceVertexIndicesAttr().Get()) == 288
    assert len(m.GetNormalsAttr().Get()) == 288
    assert len(UsdGeom.PrimvarsAPI(m).GetPrimvar('st').GetIndices()) == 288
    verified += 1
assert verified == 28
print('SMOOTH_PILLARS_SUCCESS', dest, 'meshes', verified, 'sides', N)
