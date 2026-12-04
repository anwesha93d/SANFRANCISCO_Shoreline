"""Run a small, isolated PhysX buoyancy verification; never opens the project."""
import math, traceback
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools
import carb
import omni.physx
import omni.kit.app

out = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\physics_demo\headless_physx_result.txt')
log = []
def emit(s):
    log.append(str(s))
    print('HEADLESS_BUOYANCY_TEST:',s,flush=True)

try:
    stage=Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage,.01)
    UsdPhysics.SetStageKilogramsPerUnit(stage,1.0)
    world=UsdGeom.Xform.Define(stage,'/World')
    stage.SetDefaultPrim(world.GetPrim())
    physics=UsdPhysics.Scene.Define(stage,'/World/Physics')
    physics.CreateGravityDirectionAttr().Set(Gf.Vec3f(0,-1,0))
    physics.CreateGravityMagnitudeAttr().Set(981.0)
    sphere=UsdGeom.Sphere.Define(stage,'/World/Buoy')
    sphere.CreateRadiusAttr().Set(40.)
    sphere.AddTranslateOp().Set(Gf.Vec3d(0,40,0))
    UsdPhysics.RigidBodyAPI.Apply(sphere.GetPrim())
    mass=4*math.pi*40**3/3*.0005
    UsdPhysics.MassAPI.Apply(sphere.GetPrim()).CreateMassAttr().Set(mass)
    UsdPhysics.CollisionAPI.Apply(sphere.GetPrim())
    cache=UsdUtils.StageCache.Get();id=cache.Insert(stage).ToLongInt()
    pathid=PhysicsSchemaTools.sdfPathToInt('/World/Buoy')
    sim=omni.physx.get_physx_simulation_interface(); phys=omni.physx.get_physx_interface()
    if not sim.attach_stage(id): raise RuntimeError('Could not attach the isolated stage')
    emit('attached sphere mass %.8f kg'%mass)
    def pos():
        q=phys.get_rigidbody_transformation('/World/Buoy')
        if not q.get('ret_val'): raise RuntimeError('Cannot query dynamic sphere: '+str(q))
        return float(q['position'][1])
    dt=1/120;last=pos();y0=last
    samples=[]
    for i in range(1200):
        y=pos();velocity=(y-last)/dt if i else 0.;last=y
        depth=max(0.,min(80.,40.-y))
        displaced=math.pi*depth*depth*(40.-depth/3.)
        force=.001*displaced*981.-(350.*min(1.,displaced/(4*math.pi*40**3/3))*velocity if depth else 0.)
        sim.apply_force_at_pos(id,pathid,carb.Float3(0.,force,0.),carb.Float3(0.,y,0.))
        sim.simulate(dt,i*dt);sim.fetch_results()
        if (i+1)%120==0:samples.append(round(pos(),4))
    final=pos(); emit('initial %.6f cm; per-second Y %s'%(y0,samples))
    if not samples[0]<y0-10.: raise AssertionError('Sphere did not descend under gravity')
    if not abs(final)<3.0: raise AssertionError('Sphere did not settle near equilibrium: %.4f'%final)
    emit('PASS: gravity, buoyant force and near-half-submerged equilibrium')
    sim.detach_stage()
    # Reattach a fresh stage with the authored initial state to check clean replay.
    stage2=Usd.Stage.CreateInMemory();stage2.GetRootLayer().TransferContent(stage.GetRootLayer())
    # PhysX writeback may have changed authored xforms; reset the pose and velocity.
    p=stage2.GetPrimAtPath('/World/Buoy');p.GetAttribute('xformOp:translate').Set(Gf.Vec3d(0,40,0))
    va=p.GetAttribute('physics:velocity')
    if va: va.Set(Gf.Vec3f(0,0,0))
    stageid2=cache.Insert(stage2).ToLongInt()
    if not sim.attach_stage(stageid2): raise RuntimeError('Could not attach reset stage')
    reset=pos();emit('reattached initial y %.6f cm'%reset)
    if abs(reset-40.)>.001: raise AssertionError('Reset pose mismatch')
    sim.detach_stage();emit('PASS: detached fresh-stage reset')
except Exception:
    emit('FAIL\n'+traceback.format_exc())
finally:
    out.write_text('\n'.join(log),encoding='utf-8')
    omni.kit.app.get_app().post_quit()
