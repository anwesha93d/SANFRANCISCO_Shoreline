"""Preview a PhysX-baked guided floating barrier and remove the old boat.

The physics trace uses an illustrative water force model, not a fluid solver or
the visual water shader. The open stage is changed but never saved here.
"""
import hashlib, importlib.util, json, math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

FOLDER = Path(__file__).resolve().parent
TRACE = FOLDER / 'floating_barrier_physx_trace_20261123.json'
TRACE_HASH = '1f64247cb9d6930daaa4de40af312ed0b5e6432bf764850dfcdda7d4606b4399'
WATER = Sdf.Path('/World/Water')
DECK = Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
BOAT = Sdf.Path('/Moored_Boat_PhysX_Baked_20261123')
BARRIER = Sdf.Path('/Guided_Floating_Flood_Barrier_20261123')
TIMES = (0,160,320,480,640,800,960,1120,1240)
RISES = (0.,9.144,18.288,33.528,54.864,79.248,103.632,134.112,134.112)
CHECKS = (0,310,620,930,1120,1240)
BLOCKERS = ('/World/Waterfront_Reference_Models/MOVING_overlook_deck',
            '/World/Waterfront_Reference_Models/SEPARATE_connection_deck',
            '/World/Waterfront_Reference_Models/FIXED_curved_promenade',
            '/SeaLevelDisplay_Installed/Body','/SeaLevelBuoy_PhysX_Baked')

def _helper():
    path = FOLDER/'move_background_for_depth.py'
    spec = importlib.util.spec_from_file_location('barrier_animation_guard',str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing waterfront safety helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _bounds(stage,path,t):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Missing waterfront component: '+str(path))
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty():raise RuntimeError('Cannot measure waterfront component: '+str(path))
    return b

def _read_trace():
    if not TRACE.is_file():raise RuntimeError('The tested barrier physics data is missing: '+str(TRACE))
    raw=TRACE.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if not TRACE_HASH or digest!=TRACE_HASH:raise RuntimeError('The verified barrier physics data has changed.')
    data=json.loads(raw);samples=data.get('samples_height_cm_relative_to_start',[])
    if data.get('fps')!=60 or data.get('water_keys_cm')!=[[t,r] for t,r in zip(TIMES,RISES)] or data.get('barrier_cm')!=[500,90,60] or len(samples)!=1241:
        raise RuntimeError('The barrier simulation does not match this stage timeline.')
    if any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in samples):raise RuntimeError('Invalid physics values in barrier trace.')
    if min(samples)<-15 or max(samples)>150 or abs(samples[0])>10 or abs(samples[-1]-RISES[-1])>15:
        raise RuntimeError('The barrier trajectory falls outside the guide rails.')
    return data,samples,digest

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the 0–1240 Y-up centimeter waterfront scene.')
    if stage.GetPrimAtPath(BARRIER):raise RuntimeError('The floating flood barrier is already installed.')
    water=stage.GetPrimAtPath(WATER);attr=water.GetAttribute('xformOp:translate') if water else None
    if not attr or attr.GetTimeSamples()!=list(map(float,TIMES)):raise RuntimeError('The water timeline differs from the simulation.')
    base=attr.Get(0)
    if any(abs(attr.Get(t)[1]-base[1]-r)>.002 for t,r in zip(TIMES,RISES)):raise RuntimeError('The water rise differs from the simulation.')
    data,samples,digest=_read_trace();w=_bounds(stage,WATER,0);deck=_bounds(stage,DECK,0)
    water_y=float(w.GetMax()[1]);dlo,dhi=deck.GetMin(),deck.GetMax()
    if dhi[0]-dlo[0]<500 or dhi[2]-dlo[2]<1000:raise RuntimeError('The overlook layout differs from expected.')
    # Just outside the camera-facing long side of the overlook, with enough
    # setback to keep people and guide posts off the walkway.
    x=float(dhi[0]+225.);z=float((dlo[2]+dhi[2])*.5)
    # The barrier spans z +/- 250 cm; static guide rails extend just outside.
    lo=Gf.Vec3d(x-40,water_y-170,z-275);hi=Gf.Vec3d(x+40,water_y+278,z+275)
    if lo[0]<w.GetMin()[0] or hi[0]>w.GetMax()[0] or lo[2]<w.GetMin()[2] or hi[2]>w.GetMax()[2]:raise RuntimeError('The barrier would lie outside the water.')
    if max(samples)+45 > 270 or min(samples)-45 < -170:raise RuntimeError('The barrier would leave its guide rails.')
    for t in CHECKS:
        for path in BLOCKERS:
            obj=stage.GetPrimAtPath(path)
            if not obj:
                if path=='/SeaLevelBuoy_PhysX_Baked':continue
                raise RuntimeError('Missing scene component: '+path)
            b=_bounds(stage,path,t)
            if all(lo[i] <= b.GetMax()[i]+15 and b.GetMin()[i]-15 <= hi[i] for i in range(3)):
                raise RuntimeError('The barrier or guide rails might overlap '+path+'; no changes made.')
    boat=stage.GetPrimAtPath(BOAT)
    if boat:
        desc=boat.GetCustomDataByKey('simulation') or ''
        if 'PhysX' not in str(desc):raise RuntimeError('The existing boat has unexpected content; no changes made.')
        if any(spec.layer==stage.GetSessionLayer() for spec in boat.GetPrimStack()):raise RuntimeError('The boat has a session-layer override; no changes made.')
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'helper':helper,'snapshot':helper._snapshot(stage),
            'x':x,'z':z,'water_y':water_y,'samples':samples,'data':data,'digest':digest,'boat':bool(boat)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the previous scene; do not save.')

def _material(stage,base,name,color,metal=0.):
    m=UsdShade.Material.Define(stage,base.AppendChild(name));s=UsdShade.Shader.Define(stage,m.GetPath().AppendChild('Surface'))
    s.CreateIdAttr('UsdPreviewSurface');s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.55);s.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m

def _cube(stage,path,center,size,material):
    c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1.)
    c.AddTranslateOp().Set(Gf.Vec3d(*center));c.AddScaleOp().Set(Gf.Vec3f(*size))
    if not UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material):raise RuntimeError('Could not bind barrier material.')
    return c

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(BARRIER):raise RuntimeError('The scene changed after the barrier check.')
    try:
        if plan['boat']:
            if not stage.RemovePrim(BOAT):raise RuntimeError('Could not remove the previous boat.')
            remaining=stage.GetPrimAtPath(BOAT)
            if remaining and not remaining.SetActive(False):raise RuntimeError('Could not hide the previous boat.')
            if stage.GetPrimAtPath(BOAT) and stage.GetPrimAtPath(BOAT).IsActive():raise RuntimeError('The previous boat remains active.')
        root=UsdGeom.Xform.Define(stage,BARRIER);prim=root.GetPrim()
        prim.SetCustomDataByKey('simulation','Baked CPU PhysX rigid-body buoyancy on a Y-axis prismatic guide. Analytical wave forcing is illustrative; this is not a fluid simulation.')
        prim.SetCustomDataByKey('simulationSHA256',plan['digest'])
        looks=UsdGeom.Scope.Define(stage,BARRIER.AppendChild('Looks'))
        panelmat=_material(stage,looks.GetPath(),'BarrierBlue',(.08,.30,.38))
        railmat=_material(stage,looks.GetPath(),'GuideMetal',(.32,.37,.39),.45)
        stripe=_material(stage,looks.GetPath(),'HighVisibility',(.92,.51,.045))
        x,z,y=plan['x'],plan['z'],plan['water_y']
        panel=UsdGeom.Xform.Define(stage,BARRIER.AppendChild('FloatingPanel'));op=panel.AddTranslateOp()
        _cube(stage,panel.GetPath().AppendChild('Hull'),(0,0,0),(60,90,500),panelmat)
        # A thin warm stripe sits at the visible top of the panel and does not
        # obscure the transparent water-level display or promenade.
        _cube(stage,panel.GetPath().AppendChild('UpperStripe'),(31,28,0),(3,10,490),stripe)
        for t,h in enumerate(plan['samples']):
            if not op.Set(Gf.Vec3d(x,y+h,z),Usd.TimeCode(t)):raise RuntimeError('Could not author the physics trajectory.')
        for n,side in enumerate((-1,1)):
            _cube(stage,BARRIER.AppendChild('GuidePost_%d'%n),(x,y+50,z+side*260),(14,440,14),railmat)
            _cube(stage,BARRIER.AppendChild('GuideCap_%d'%n),(x,y+274,z+side*260),(26,8,26),stripe)
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('Existing waterfront animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    if plan['boat']:print('Removed the old boat.')
    print('Installed a PhysX-baked, rail-guided floating barrier beside the overlook. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    from omni.kit.viewport.utility import get_active_viewport
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
