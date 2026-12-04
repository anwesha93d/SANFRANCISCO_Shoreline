"""Independent CPU PhysX test on a copy of the scene's sea-level curve."""
import json, math, sys, traceback
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools
import carb, omni.physx, omni.kit.app

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\physics_demo')
sys.path.insert(0,str(folder))
from buoyancy_model import vertical_force_kg_cm_s2
out=folder/'headless_physx_curve_result.txt'; log=[]
def emit(s):
    log.append(str(s));print('HEADLESS_CURVE_TEST:',s,flush=True)
keys=[(0,0.),(160,9.144),(320,18.288),(480,33.528),(640,54.864),
      (800,79.248),(960,103.632),(1120,134.112),(1240,134.112)]
def water(frame):
    for (t0,a),(t1,b) in zip(keys,keys[1:]):
        if frame<=t1:
            return a+(b-a)*(frame-t0)/(t1-t0), (b-a)*60./(t1-t0)
    return keys[-1][1],0.
try:
    stage=Usd.Stage.CreateInMemory();UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage,.01);UsdPhysics.SetStageKilogramsPerUnit(stage,1.)
    root=UsdGeom.Xform.Define(stage,'/World');stage.SetDefaultPrim(root.GetPrim())
    scene=UsdPhysics.Scene.Define(stage,'/World/Physics')
    scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0,-1,0));scene.CreateGravityMagnitudeAttr().Set(981.)
    sphere=UsdGeom.Sphere.Define(stage,'/World/Buoy');sphere.CreateRadiusAttr().Set(40.)
    tr=sphere.AddTranslateOp();tr.Set(Gf.Vec3d(0,0,0))
    body=UsdPhysics.RigidBodyAPI.Apply(sphere.GetPrim())
    vel=body.CreateVelocityAttr();vel.Set(Gf.Vec3f(0,0,0));ang=body.CreateAngularVelocityAttr();ang.Set(Gf.Vec3f(0,0,0))
    mass=4*math.pi*40**3/3*.0005;UsdPhysics.MassAPI.Apply(sphere.GetPrim()).CreateMassAttr().Set(mass)
    UsdPhysics.CollisionAPI.Apply(sphere.GetPrim())
    cache=UsdUtils.StageCache.Get();sid=cache.Insert(stage).ToLongInt();pid=PhysicsSchemaTools.sdfPathToInt('/World/Buoy')
    sim=omni.physx.get_physx_simulation_interface();phys=omni.physx.get_physx_interface()
    if not sim.attach_stage(sid):raise RuntimeError('attach_stage failed')
    def pos():
        d=phys.get_rigidbody_transformation('/World/Buoy')
        if not d.get('ret_val'):raise RuntimeError('Position unavailable: '+str(d))
        return float(d['position'][1])
    dt=1/60.;summaries=[];baked=None
    for cycle in range(2):
        initial=pos(); previous=initial; checkpoints={}; maxerror=0.;curve=[initial]
        if abs(initial)>.01:raise AssertionError('Initial reset height %.4f'%initial)
        for frame in range(1240):
            y=pos();velocity=(y-previous)/dt if frame else 0.;previous=y
            surface,water_speed=water(frame)
            force=vertical_force_kg_cm_s2(40.,y,surface,velocity,water_speed,damping_kg_s=350.)
            sim.apply_force_at_pos(sid,pid,carb.Float3(0.,force,0.),carb.Float3(0.,y,0.))
            sim.simulate(dt,(cycle*1240+frame)*dt);sim.fetch_results()
            surface2,_=water(frame+1);y2=pos();curve.append(y2);maxerror=max(maxerror,abs(y2-surface2))
            if frame+1 in (160,320,640,960,1120,1240):checkpoints[frame+1]=(round(surface2,3),round(y2,3))
        emit('cycle %d checkpoint water/y %s max_tracking_error %.3f cm'%(cycle+1,checkpoints,maxerror))
        if abs(pos()-134.112)>5.:raise AssertionError('Buoy did not follow rising water')
        summaries.append(checkpoints)
        if cycle==0: baked=curve
        if cycle==0:
            # Test a timeline-wrap reset on the same attached physics stage.
            tr.Set(Gf.Vec3d(0,0,0));vel.Set(Gf.Vec3f(0,0,0));ang.Set(Gf.Vec3f(0,0,0));sim.flush_changes()
            reset=pos();emit('same-stage pose after transform+zero-velocity flush %.6f cm'%reset)
            if abs(reset)>.01:raise AssertionError('Same-stage pose reset failed')
    if abs(summaries[0][1240][1]-summaries[1][1240][1])>.05:raise AssertionError('Replay differs')
    (folder/'buoyancy_simulated_curve.json').write_text(json.dumps({
        'description':'PhysX sphere response to animated still-water level, baked once for repeatable playback',
        'source_water_samples_cm':keys, 'fps':60, 'stage_meters_per_unit':0.01,
        'stage_kilograms_per_unit':1.0, 'radius_cm':40.0, 'mass_kg':mass,
        'density_water_kg_m3':1000.0, 'gravity_cm_s2':981.0, 'linear_drag_kg_s':350.0,
        'height_cm_relative_to_water_at_frame_zero':baked},indent=2),encoding='utf-8')
    emit('PASS: two repeatable cycles of the 2030–2100 rise and hold')
    sim.detach_stage()
except Exception:
    emit('FAIL\n'+traceback.format_exc())
finally:
    out.write_text('\n'.join(log),encoding='utf-8');omni.kit.app.get_app().post_quit()
