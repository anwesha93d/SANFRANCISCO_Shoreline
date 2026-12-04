"""Move the existing animated sailboat across the camera-facing bridge view.

The bridge deck is too low for this boat's mast, so the course passes along
the near side of the bridge. Existing water height and boat roll are retained.
"""
from pathlib import Path
import math
from pxr import Gf, Sdf, Usd, UsdGeom

BOAT = '/World/Present_Shore_Life_2026/Sailboat'
BRIDGE = '/World/Golden_Gate_Bridge_Connected'
BOARD = '/World/Present_Water_Story_2026/Floating_Display'
WATER = '/World/Present_Water/Water_Surface'
SIDEWALK = '/World/HQ_free_long_sidewalk_3'
ROCKS = ('Moss_Rock_06_Free_Rock_Pack_Vol_01', 'Moss_Rock_06_Free_Rock_Pack_Vol_02',
         'Moss_Rock_14_Free_Rock_Pack_Vol', 'Moss_Rock_06_Free_Rock_Pack_Vol_04')

def bounds(stage, prim):
    stage.Load(prim.GetPath())
    return UsdGeom.BBoxCache(0, ['default', 'render', 'proxy']).ComputeWorldBound(prim).ComputeAlignedBox()

def project(view, projection, point):
    q = Gf.Vec4d(point[0], point[1], point[2], 1) * view * projection
    if q[3] <= 1e-8: return None
    return float(q[0]/q[3]), float(q[1]/q[3])

def view_matrices(stage, viewport):
    try:
        view, proj = Gf.Matrix4d(viewport.view), Gf.Matrix4d(viewport.projection)
        if abs(view.GetDeterminant()) < 1e-10 or abs(proj.GetDeterminant()) < 1e-10: raise ValueError()
        return view, proj
    except Exception:
        camera = stage.GetPrimAtPath('/Present_Foundation_Camera')
        if not camera: raise RuntimeError('Please frame the bridge in the viewport and try again.')
        c = UsdGeom.Camera(camera).GetCamera(Usd.TimeCode(0))
        c.transform = UsdGeom.XformCache(0).GetLocalToWorldTransform(camera)
        return c.frustum.ComputeViewMatrix(), c.frustum.ComputeProjectionMatrix()

def overlaps(box, x, z, margin):
    a, b = box.GetMin(), box.GetMax()
    return a[0]-margin < x < b[0]+margin and a[2]-margin < z < b[2]+margin

def pos(cx, cz, rx, rz, phase):
    return cx + rx*math.cos(phase), cz + rz*math.sin(phase)

def course(stage, viewport, waterbox, bridgebox, obstacles, boardbox, y, radius, min_visible=190):
    view, proj = view_matrices(stage, viewport)
    camera_x = view.GetInverse().ExtractTranslation()[0]
    bridge_a, bridge_b = bridgebox.GetMin(), bridgebox.GetMax()
    # Work on the side of the bridge facing the active camera.
    direction = 1 if camera_x >= (bridge_a[0]+bridge_b[0])/2 else -1
    bridge_edge = bridge_b[0] if direction > 0 else bridge_a[0]
    a, b = boardbox.GetMin(), boardbox.GetMax()
    projected = [project(view, proj, Gf.Vec3d(x, yy, z)) for x in (a[0], b[0]) for yy in (a[1], b[1]) for z in (a[2], b[2])]
    rect = (min(p[0] for p in projected), max(p[0] for p in projected), min(p[1] for p in projected), max(p[1] for p in projected)) if all(projected) else None
    w0, w1 = waterbox.GetMin(), waterbox.GetMax()
    middle = (bridge_a[2] + bridge_b[2]) / 2
    candidates = []
    for rx in (700., 800., 900., 1000.):
        for rz in (1200., 1100., 1000., 900., 800.):
            if min(rx*rx/rz, rz*rz/rx) < 350: continue
            for distance in (450., 650., 900., 1200., 1600.):
                cx = bridge_edge + direction*(radius + distance + rx)
                for offset in (0., -500., 500., -1000., 1000., -1500., 1500.):
                    cz = middle + offset
                    inside = 0; samples = []; safe = True
                    for t in range(0, 661, 3):
                        phase = 2*math.pi*t/660
                        x,z = pos(cx,cz,rx,rz,phase)
                        if not(w0[0]+radius < x < w1[0]-radius and w0[2]+radius < z < w1[2]-radius): safe=False; break
                        if overlaps(bridgebox,x,z,radius) or any(overlaps(ob,x,z,radius) for ob in obstacles): safe=False; break
                        p = project(view,proj,Gf.Vec3d(x,y+180,z))
                        if p and -.94 < p[0] < .94 and -.9 < p[1] < .9:
                            corners = [project(view,proj,Gf.Vec3d(x+xx,y+yy,z+zz)) for xx in (-radius,radius) for yy in (0,450) for zz in (-radius,radius)]
                            if not all(corners): continue
                            r = (min(v[0] for v in corners),max(v[0] for v in corners),min(v[1] for v in corners),max(v[1] for v in corners))
                            if rect and r[0]<rect[1]+.02 and r[1]>rect[0]-.02 and r[2]<rect[3]+.02 and r[3]>rect[2]-.02: continue
                            inside += 1; samples.append(p)
                    if not safe or inside < min_visible: continue
                    span = max(p[0] for p in samples)-min(p[0] for p in samples) if samples else 0.
                    # Prefer a visible, substantial sweep with modest travel speed.
                    score = span + .2*inside/221 - .00003*(rx+rz) - .00003*distance
                    candidates.append((score,cx,cz,rx,rz))
    if not candidates:
        if viewport is not None:
            print('Using the saved waterfront camera to choose a clear route.')
            return course(stage, None, waterbox, bridgebox, obstacles, boardbox, y, radius, 190)
        if min_visible:
            print('Selecting a safe route even though the saved view is narrow.')
            return course(stage, None, waterbox, bridgebox, obstacles, boardbox, y, radius, 0)
        raise RuntimeError('No safe route was found around the current waterfront objects; the scene has not been changed.')
    return max(candidates)[1:]

def run(stage, viewport=None):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer = stage.GetRootLayer()
    if Path(layer.realPath).name.lower() != 'sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer() != layer: raise RuntimeError('Set the present USD root layer as the Edit Target.')
    if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected the Y-up centimetre present scene.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode()) != (0,660): raise RuntimeError('The animation timeline has changed; no changes made.')
    world = stage.GetPrimAtPath('/World'); boat=stage.GetPrimAtPath(BOAT)
    bridge=stage.GetPrimAtPath(BRIDGE); board=stage.GetPrimAtPath(BOARD)
    water=stage.GetPrimAtPath(WATER); shore=stage.GetPrimAtPath(SIDEWALK)
    if not all([world,boat,bridge,board,water,shore]): raise RuntimeError('The existing boat or waterfront objects could not be found.')
    move=boat.GetAttribute('xformOp:translate'); yaw=boat.GetAttribute('xformOp:rotateY'); scale=boat.GetAttribute('xformOp:scale')
    keys=move.GetTimeSamples() if move else []
    if not move or not yaw or not scale or len(keys)<20 or not yaw.GetTimeSamples():
        raise RuntimeError('The previous moving-sailboat animation was not found. Run the sailboat and birds script first.')
    wm=UsdGeom.XformCache(0).GetLocalToWorldTransform(world)
    if any((wm.TransformDir(v)-v).GetLength()>1e-6 for v in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1))): raise RuntimeError('The world transform has changed; no changes made.')
    boatasset=Path(layer.realPath).parent/'assets'/'Present_Sailboat_2026.usda'
    if not boatasset.is_file(): raise RuntimeError('The sailboat asset is missing from the project assets folder.')
    asset=Usd.Stage.Open(str(boatasset)); bb=UsdGeom.BBoxCache(0,['default','render','proxy']).ComputeWorldBound(asset.GetDefaultPrim()).ComputeAlignedBox()
    factor=scale.Get()[0];radius=math.hypot(bb.GetSize()[0]/2,bb.GetSize()[2]/2)*factor+25
    if not 250 < radius < 400: raise RuntimeError('The sailboat scale has changed; no changes made.')
    waterbox=bounds(stage,water);bridgebox=bounds(stage,bridge);boardbox=bounds(stage,board);shorebox=bounds(stage,shore)
    if any(box.IsEmpty() for box in (waterbox,bridgebox,boardbox,shorebox)): raise RuntimeError('Could not measure the waterfront geometry.')
    obstacles=[boardbox,shorebox]
    for name in ROCKS:
        p=stage.GetPrimAtPath('/World/'+name)
        if p and p.IsActive() and UsdGeom.Imageable(p).ComputeVisibility() != 'invisible':
            box=bounds(stage,p)
            if not box.IsEmpty(): obstacles.append(box)
    originals={t:move.Get(Usd.TimeCode(t)) for t in keys}; y=wm.Transform(originals[keys[0]])[1]
    cx,cz,rx,rz=course(stage,viewport,waterbox,bridgebox,obstacles,boardbox,y,radius)
    inv=wm.GetInverse(); snapshot=layer.ExportToString()
    try:
        last=None
        for t in keys:
            phase=2*math.pi*t/660.;x,z=pos(cx,cz,rx,rz,phase);old=originals[t]
            local=inv.Transform(Gf.Vec3d(x,wm.Transform(old)[1],z))
            move.Set(type(old)(local[0],old[1],local[2]),Usd.TimeCode(t))
            heading=math.degrees(math.atan2(-rz*math.cos(phase),-rx*math.sin(phase)))
            if last is not None: heading=last+(heading-last+180)%360-180
            yaw.Set(float(heading),Usd.TimeCode(t));last=heading
        move.Set(move.Get(Usd.TimeCode(0)));yaw.Set(float(yaw.Get(Usd.TimeCode(0))))
        boat.CreateAttribute('userProperties:course',Sdf.ValueTypeNames.String,custom=True).Set('Illustrative closed course across the camera-facing side of the bridge; existing water height, bob, and roll retained.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot): raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Boat now travels across the front of the bridge, clear of the supports and shoreline.')
    print('Existing water, birds, displays and timeline are unchanged. Play and review before saving.')

if __name__ == '__main__':
    import omni.usd, omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before running this script.')
    run(omni.usd.get_context().get_stage(),get_active_viewport())
