"""Synchronize selected overlook components with the existing CSV water animation.

Run in USD Composer on the working copy. This is a visual animation, not a
buoyancy calculation or an articulated gangway. Does not save the stage.
"""
from collections import Counter
import re

from pxr import Gf, Usd, UsdGeom


FAMILIES = {
    "MOVING_overlook_deck": 1,
    "MOVING_column_sleeve": 4,
    "MOVING_telescoping_rod": 4,
    "MOVING_lower_collar": 4,
    "MOVING_upper_collar": 4,
    "Bench_back": 2,
    "Bench_leg": 4,
    "Bench_seat": 2,
    "Planter": 2,
    "Plant_leaves": 30,
    "Overlook_edge_fascia": 2,
    "Overlook_end_post": 7,
    "Overlook_end_rail": 3,
    "Overlook_rail": 6,
    "Overlook_rail_post": 26,
    "Overlook_stone_paving": 1,
    "Paver_joint": 22,
    "Under_deck_crossbeam": 5,
    "Access_edge_post": 4,
    "Entry_edge": 6,
}
WATER_PATH = "/World/Water"
OVERLOOK_PATH = "/World/Waterfront_Reference_Models"
OLD_CURVE_PATH = "/World/PushGraph/WaterCurveNode"
EXPECTED_FRAMES = list(range(0, 701, 100))
EXPECTED_RISE_CM = [0, 9.144, 18.288, 33.528, 54.864, 79.248, 103.632, 134.112]


def _near(a, b, eps=1e-5):
    return abs(float(a) - float(b)) < eps


def _same_matrix(a, b, eps=1e-6):
    return all(_near(a[i][j], b[i][j], eps) for i in range(4) for j in range(4))


def animate_overlook(stage):
    if not stage:
        raise RuntimeError("No stage is open.")
    if stage.GetEditTarget().GetLayer() != stage.GetRootLayer():
        raise RuntimeError("Select the root layer as the edit target before running.")
    if not stage.GetRootLayer().permissionToEdit:
        raise RuntimeError("The root layer is not editable.")
    if UsdGeom.GetStageUpAxis(stage) != "Y" or not _near(UsdGeom.GetStageMetersPerUnit(stage), 0.01):
        raise RuntimeError("Expected a Y-up stage measured in centimeters.")
    if stage.GetInterpolationType() != Usd.InterpolationTypeLinear:
        raise RuntimeError("The stage interpolation is not linear; inspect it before continuing.")

    old_curve = stage.GetPrimAtPath(OLD_CURVE_PATH)
    if old_curve and old_curve.IsActive():
        raise RuntimeError("The old water animation curve is active. Disable it first.")

    water = stage.GetPrimAtPath(WATER_PATH)
    ref = stage.GetPrimAtPath(OVERLOOK_PATH)
    if not water or not ref or not water.IsActive() or not ref.IsActive():
        raise RuntimeError("The water or referenced overlook is unavailable.")
    if not ref.IsLoaded():
        raise RuntimeError("Load the waterfront reference before running.")
    move = water.GetAttribute("xformOp:translate")
    if not move or list(move.GetTimeSamples()) != EXPECTED_FRAMES:
        raise RuntimeError("Water does not have the expected eight decade samples.")
    start = move.Get(EXPECTED_FRAMES[0])
    if start is None:
        raise RuntimeError("Water start position could not be read.")
    for frame, rise in zip(EXPECTED_FRAMES, EXPECTED_RISE_CM):
        value = move.Get(frame)
        if value is None or not (_near(value[0], start[0]) and _near(value[2], start[2]) and _near(value[1] - start[1], rise)):
            raise RuntimeError("Water sample at frame %s does not match the CSV scenario." % frame)

    members = []
    counts = Counter()
    for prim in ref.GetChildren():
        family = re.sub(r"_\d+$", "", prim.GetName())
        if family in FAMILIES:
            members.append(prim)
            counts[family] += 1
    if dict(counts) != FAMILIES:
        raise RuntimeError("Overlook parts differ from the expected model: %s" % dict(counts))

    originals = []
    for prim in members:
        if prim.IsInstanceProxy() or not prim.IsActive():
            raise RuntimeError("Part is inactive or inside an instance: %s" % prim.GetPath())
        transform = UsdGeom.Xformable(prim)
        op_order = prim.GetAttribute("xformOpOrder").Get()
        translate = prim.GetAttribute("xformOp:translate")
        if not translate or not op_order or op_order[0] != "xformOp:translate" or transform.GetResetXformStack():
            raise RuntimeError("Unexpected transform on %s" % prim.GetPath())
        if translate.GetTimeSamples():
            raise RuntimeError("Existing movement keys on %s; no changes made." % prim.GetPath())
        base = translate.Get(0)
        if base is None:
            raise RuntimeError("Missing start position on %s" % prim.GetPath())
        originals.append((prim, translate, base))

    start_cache = UsdGeom.XformCache(Usd.TimeCode(0))
    ref_world = start_cache.GetLocalToWorldTransform(ref)
    water_parent_world = start_cache.GetLocalToWorldTransform(water.GetParent())
    if abs(ref_world.GetDeterminant()) < 1e-12:
        raise RuntimeError("The overlook transform is not invertible.")
    for frame in EXPECTED_FRAMES:
        cache = UsdGeom.XformCache(Usd.TimeCode(frame))
        if not _same_matrix(cache.GetLocalToWorldTransform(ref), ref_world) or not _same_matrix(cache.GetLocalToWorldTransform(water.GetParent()), water_parent_world):
            raise RuntimeError("A parent transform changes over time; no changes made.")

    changes = []
    for frame in EXPECTED_FRAMES:
        value = move.Get(frame)
        water_delta = Gf.Vec3d(*(value[i] - start[i] for i in range(3)))
        world_delta = water_parent_world.TransformDir(water_delta)
        local_delta = ref_world.GetInverse().TransformDir(world_delta)
        for prim, translate, base in originals:
            v = type(base)(*(base[i] + local_delta[i] for i in range(3)))
            changes.append((translate, frame, v))

    written = []
    try:
        for translate, frame, value in changes:
            if not translate.Set(value, Usd.TimeCode(frame)):
                raise RuntimeError("Could not write %s at frame %s" % (translate.GetPath(), frame))
            written.append((translate, frame))
        sample_deck = stage.GetPrimAtPath(OVERLOOK_PATH + "/MOVING_overlook_deck")
        cache0 = UsdGeom.XformCache(Usd.TimeCode(0))
        cache_end = UsdGeom.XformCache(Usd.TimeCode(700))
        deck_delta = cache_end.GetLocalToWorldTransform(sample_deck).ExtractTranslation() - cache0.GetLocalToWorldTransform(sample_deck).ExtractTranslation()
        expected_delta = water_parent_world.TransformDir(Gf.Vec3d(0, EXPECTED_RISE_CM[-1], 0))
        if not all(_near(deck_delta[i], expected_delta[i], 0.0001) for i in range(3)):
            raise RuntimeError("Deck displacement did not match the water; changes will be rolled back.")
    except Exception:
        for translate, frame in reversed(written):
            translate.ClearAtTime(Usd.TimeCode(frame))
        raise

    print("Animated %s overlook parts across %s CSV levels." % (len(members), len(EXPECTED_FRAMES)))
    print("2030 frame 0: original position; 2100 frame 700: deck rise %.3f cm." % deck_delta[1])
    print("The shore-side connector was not animated and will need a separate solution.")
    print("This is a visual animation, not buoyancy or a physics validation. Stage is not saved.")


if __name__ == "__main__":
    import omni.usd
    animate_overlook(omni.usd.get_context().get_stage())
