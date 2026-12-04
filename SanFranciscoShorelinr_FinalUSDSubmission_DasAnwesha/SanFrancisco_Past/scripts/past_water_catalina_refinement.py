"""Subtly quicken the existing past ocean and hide Catalina's flat mesh base.

Run once in the open SanFrancisco_Past scene while paused. Changes stay in the
open stage until saved. The island's topology, material and shoreline are kept;
only flat, lowest faces are marked as mesh holes. Wave amplitude is unchanged.
"""
from pathlib import Path
from pxr import Gf, Usd, UsdGeom

SHADER = '/Past_Realistic_Ocean_20261129/Looks/Ocean/Shader'
WATER = '/Past_Realistic_Ocean_20261129/Water'
ISLAND = '/World/Catalina_Island_California_Pacific_Ocean/Meshes/Sketchfab_model/skfb_offset/Object_2/Object_3/Object_0'
MARKER = 'pastOceanSpeedFactor20261129'


def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd before running this adjustment.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer before running this adjustment.')
    sp, wp, ip = [stage.GetPrimAtPath(p) for p in (SHADER, WATER, ISLAND)]
    if not sp or not wp or not ip or not ip.IsA(UsdGeom.Mesh):
        raise RuntimeError('The expected ocean or Catalina mesh is missing.')
    if sp.GetCustomDataByKey(MARKER):
        print('This water and Catalina adjustment is already applied; nothing repeated.')
        return
    attrs = [sp.GetAttribute(n) for n in ('inputs:level_progressive_v_motion', 'inputs:waves_phase')]
    samples = [a.GetTimeSamples() for a in attrs]
    if any(not a or a.GetConnections() for a in attrs) or any(len(t) < 17 for t in samples):
        raise RuntimeError('The ocean motion differs from the expected animation.')
    if stage.GetStartTimeCode() != 0 or stage.GetEndTimeCode() < 800:
        raise RuntimeError('Expected the past scene timeline to include frames 0 through 800.')
    mesh = UsdGeom.Mesh(ip)
    points = mesh.GetPointsAttr().Get()
    counts = mesh.GetFaceVertexCountsAttr().Get()
    indices = mesh.GetFaceVertexIndicesAttr().Get()
    if not points or not counts or not indices or sum(counts) != len(indices):
        raise RuntimeError('Catalina mesh geometry is not available.')
    matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(ip)
    heights = [matrix.Transform(Gf.Vec3d(p))[1] for p in points]
    floor = min(heights)
    waterbox = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default', 'render', 'proxy']).ComputeWorldBound(wp).ComputeAlignedRange()
    if waterbox.IsEmpty() or floor >= waterbox.GetMin()[1]:
        raise RuntimeError('Cannot confirm the flat base is below the water surface.')
    old_holes = list(mesh.GetHoleIndicesAttr().Get() or [])
    holes = set(old_holes)
    offset = 0
    for i, count in enumerate(counts):
        face = indices[offset:offset + count]
        offset += count
        if all(heights[v] <= floor + 0.25 for v in face):
            holes.add(i)
    new_count = len(holes) - len(set(old_holes))
    if new_count < 10 or new_count > len(counts) * .95:
        raise RuntimeError('The flat base could not be identified safely; nothing changed.')
    # Snapshot source values before any edits. The original motion repeats every
    # 400 frames; sample that existing cycle at 1.25x, preserving its amplitude.
    times = list(range(0, 801, 20))
    source = [[a.Get(Usd.TimeCode(t)) for t in ts] for a, ts in zip(attrs, samples)]
    end = stage.GetEndTimeCode()
    times += [float(end)] if end > 800 else []
    values = [[a.Get(Usd.TimeCode((t * 1.25) % 400.0)) for t in times] for a in attrs]
    for a in attrs:
        if abs(a.Get(0) - a.Get(400)) > 1e-5 or abs(a.Get(0) - a.Get(800)) > 1e-5:
            raise RuntimeError('Ocean cycle is not the expected 400-frame loop.')
    try:
        mesh.CreateHoleIndicesAttr().Set(sorted(holes))
        for a, ts, vs in zip(attrs, samples, values):
            for t in ts:
                a.ClearAtTime(Usd.TimeCode(t))
            for t, value in zip(times, vs):
                a.Set(value, Usd.TimeCode(t))
        sp.SetCustomDataByKey(MARKER, 1.25)
        print('Past ocean is 25% faster; Catalina flat base faces hidden:', new_count)
        print('Scene remains unsaved. Review the camera view and playback, then save when satisfied.')
    except Exception:
        mesh.CreateHoleIndicesAttr().Set(old_holes)
        for a, old_times, old_values in zip(attrs, samples, source):
            for t in a.GetTimeSamples():
                a.ClearAtTime(Usd.TimeCode(t))
            for t, value in zip(old_times, old_values):
                a.Set(value, Usd.TimeCode(t))
        sp.ClearCustomDataByKey(MARKER)
        raise


if __name__ == '__main__':
    import omni.timeline, omni.usd
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
