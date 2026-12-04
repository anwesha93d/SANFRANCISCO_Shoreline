from pxr import Gf, Usd, UsdGeom

ROOT = '/World/Waterfront_Reference_Models'
EXPECTED = {
    'MOVING_overlook_deck': 1,
    'Overlook_stone_paving': 1,
    'Paver_joint': 22,
    'Under_deck_crossbeam': 5,
    'Overlook_edge_fascia': 2,
    'Overlook_rail_post': 26,
    'Overlook_rail': 6,
    'Overlook_end_post': 7,
    'Overlook_end_rail': 3,
    'Access_edge_post': 4,
    'Entry_edge': 6,
    'Bench_seat': 2,
    'Bench_back': 2,
    'Bench_leg': 4,
    'Planter': 2,
    'Plant_leaves': 30,
    'MOVING_column_sleeve': 4,
    'MOVING_upper_collar': 4,
    'MOVING_lower_collar': 4,
    'MOVING_telescoping_rod': 4,
}
SAMPLES_CM = [(0,0), (100,9.144), (200,18.288), (300,33.528), (400,54.864), (500,79.248), (600,103.632), (700,134.112)]

def category(name):
    for prefix in EXPECTED:
        tail = name[len(prefix):]
        if name == prefix or (name.startswith(prefix + '_') and tail[1:].isdigit()):
            return prefix
    return None

def prepare(stage):
    root = stage.GetPrimAtPath(ROOT)
    if not root or not root.IsLoaded():
        raise RuntimeError('Waterfront reference is absent or unloaded.')
    if root.IsInstance():
        raise RuntimeError('Waterfront reference is instanceable; it cannot be edited as expected.')
    if stage.GetEditTarget().GetLayer().timeCodesPerSecond != stage.GetTimeCodesPerSecond():
        raise RuntimeError('Edit layer timing does not match stage timing; refusing to create misaligned keys.')
    vector = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(root).TransformDir(Gf.Vec3d(0, 0, 1))
    if (vector - Gf.Vec3d(0, 100, 0)).GetLength() > 0.001:
        raise RuntimeError('Reference unit or orientation changed; cannot use local-Z conversion.')
    found = {prefix: [] for prefix in EXPECTED}
    for prim in root.GetChildren():
        name = category(prim.GetName())
        if name:
            found[name].append(prim)
    actual = {name: len(prims) for name, prims in found.items()}
    if actual != EXPECTED:
        raise RuntimeError('Unexpected model inventory: ' + str(actual))
    objects = []
    for prims in found.values():
        for prim in prims:
            op = prim.GetAttribute('xformOp:translate')
            if not op or op.Get() is None or op.GetTimeSamples():
                raise RuntimeError('Missing, empty, or animated position: ' + str(prim.GetPath()))
            value = op.Get()
            if not isinstance(value, (Gf.Vec3d, Gf.Vec3f)):
                raise RuntimeError('Unexpected position type: ' + str(prim.GetPath()))
            objects.append((prim, op, value))
    return objects

def apply(stage, objects):
    for prim, op, base in objects:
        for frame, delta_cm in SAMPLES_CM:
            xyz = type(base)(base[0], base[1], base[2] + delta_cm/100.0)
            if not op.Set(xyz, Usd.TimeCode(frame)):
                raise RuntimeError('Could not animate ' + str(prim.GetPath()))
    return len(objects)
