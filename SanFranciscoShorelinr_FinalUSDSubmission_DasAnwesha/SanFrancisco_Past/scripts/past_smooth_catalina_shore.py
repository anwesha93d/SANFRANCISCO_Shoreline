"""Trim Catalina's low flat border at the waterline, preserving its texture.

Runs on the open past stage and does not save it. Original island asset remains
untouched: the reshaped mesh is authored as an override on the past scene.
"""
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, Vt

ISLAND = '/World/Catalina_Island_California_Pacific_Ocean/Meshes/Sketchfab_model/skfb_offset/Object_2/Object_3/Object_0'
WATER = '/Past_Realistic_Ocean_20261129/Water'
MARK = 'catalinaWaterlineTrim20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer first.')
    p, w = stage.GetPrimAtPath(ISLAND), stage.GetPrimAtPath(WATER)
    if not p or not p.IsA(UsdGeom.Mesh) or not w:
        raise RuntimeError('Could not find Catalina or its water surface.')
    if p.GetCustomDataByKey(MARK):
        print('Catalina shoreline was already refined.')
        return
    m = UsdGeom.Mesh(p)
    points = list(m.GetPointsAttr().Get() or [])
    counts = list(m.GetFaceVertexCountsAttr().Get() or [])
    indices = list(m.GetFaceVertexIndicesAttr().Get() or [])
    normals = list(m.GetNormalsAttr().Get() or [])
    uv = UsdGeom.PrimvarsAPI(p).GetPrimvar('st0')
    uvs = list(uv.Get() or []) if uv else []
    if (not points or not counts or any(c != 3 for c in counts) or len(indices) != 3*len(counts)
            or len(normals) != len(points) or m.GetNormalsInterpolation() != 'vertex'
            or not uv or uv.IsIndexed() or uv.GetInterpolation() != 'vertex' or len(uvs) != len(points)):
        raise RuntimeError('Catalina geometry or texture mapping differs from expected; no edits made.')
    tracked = [m.GetPointsAttr(), m.GetFaceVertexCountsAttr(), m.GetFaceVertexIndicesAttr(),
               m.GetNormalsAttr(), uv.GetAttr(), m.GetExtentAttr(), m.GetHoleIndicesAttr()]
    if any(a.GetTimeSamples() for a in tracked):
        raise RuntimeError('Catalina mesh has animated geometry; no edits made.')
    matrix = UsdGeom.XformCache(Usd.TimeCode.Default()).GetLocalToWorldTransform(p)
    heights = [matrix.Transform(Gf.Vec3d(v))[1] for v in points]
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default','render','proxy']).ComputeWorldBound(w).ComputeAlignedRange()
    if bounds.IsEmpty():
        raise RuntimeError('Cannot locate the water surface.')
    level = float(bounds.GetMax()[1]) - 0.2
    floor = min(heights)
    if not floor < level < max(heights):
        raise RuntimeError('The waterline does not cross Catalina as expected.')
    oldholes = list(m.GetHoleIndicesAttr().Get() or [])
    if any(i < 0 or i >= len(counts) or max(heights[v] for v in indices[3*i:3*i+3]) > floor + .25 for i in oldholes):
        raise RuntimeError('Existing Catalina holes are not just the old flat base; no edits made.')
    new_points, new_normals, new_uvs, new_indices = [], [], [], []
    mapping = {}
    def vertex(a, b=None):
        if b is None:
            key = ('v', a); weight = 0.0
        else:
            if a > b: a,b = b,a
            key = ('e', a,b)
            denom = heights[b]-heights[a]
            if abs(denom) < 1e-12: raise RuntimeError('Cannot interpolate a shoreline edge.')
            weight = (level-heights[a])/denom
        if key not in mapping:
            if b is None:
                pt, normal, tex = points[a], normals[a], uvs[a]
            else:
                pt = points[a]*(1-weight)+points[b]*weight
                normal = normals[a]*(1-weight)+normals[b]*weight
                if normal.GetLength() > 1e-10: normal = normal.GetNormalized()
                tex = uvs[a]*(1-weight)+uvs[b]*weight
            mapping[key] = len(new_points)
            new_points.append(pt); new_normals.append(normal); new_uvs.append(tex)
        return mapping[key]
    for f in range(len(counts)):
        tri = indices[3*f:3*f+3]
        polygon = []
        for j in range(3):
            a,b = tri[j-1],tri[j]
            inside_a, inside_b = heights[a]>=level, heights[b]>=level
            if inside_b:
                if not inside_a: polygon.append(vertex(a,b))
                polygon.append(vertex(b))
            elif inside_a:
                polygon.append(vertex(a,b))
        for j in range(1,len(polygon)-1):
            face = [polygon[0],polygon[j],polygon[j+1]]
            if len(set(face)) == 3: new_indices.extend(face)
    if len(new_indices) < 30 or len(new_indices) >= len(indices) or not new_points:
        raise RuntimeError('The waterline trim did not produce a valid shoreline; no edits made.')
    # These geometry attributes are expected to come from the original island
    # reference, so we can remove our local override on rollback if necessary.
    for a in tracked[:-1]:
        if layer.GetAttributeAtPath(a.GetPath()):
            raise RuntimeError('Catalina already has local geometry edits; preserving them.')
    old_holes = m.GetHoleIndicesAttr().Get()
    try:
        m.GetPointsAttr().Set(Vt.Vec3fArray(new_points))
        m.GetNormalsAttr().Set(Vt.Vec3fArray(new_normals))
        uv.GetAttr().Set(Vt.Vec2fArray(new_uvs))
        m.GetFaceVertexCountsAttr().Set(Vt.IntArray([3]*(len(new_indices)//3)))
        m.GetFaceVertexIndicesAttr().Set(Vt.IntArray(new_indices))
        mn = Gf.Vec3f(*(min(v[i] for v in new_points) for i in range(3)))
        mx = Gf.Vec3f(*(max(v[i] for v in new_points) for i in range(3)))
        m.GetExtentAttr().Set(Vt.Vec3fArray([mn,mx]))
        m.GetHoleIndicesAttr().Set(Vt.IntArray())
        p.SetCustomDataByKey(MARK, True)
        print('Catalina shoreline trimmed smoothly to the waterline:',len(new_indices)//3,'triangles. Scene not saved.')
    except Exception:
        for a in tracked[:-1]: a.Clear()
        m.GetHoleIndicesAttr().Set(old_holes)
        p.ClearCustomDataByKey(MARK)
        raise

if __name__ == '__main__':
    import omni.timeline, omni.usd
    if omni.timeline.get_timeline_interface().is_playing():
        raise RuntimeError('Pause playback before adjusting the shoreline.')
    apply(omni.usd.get_context().get_stage())
