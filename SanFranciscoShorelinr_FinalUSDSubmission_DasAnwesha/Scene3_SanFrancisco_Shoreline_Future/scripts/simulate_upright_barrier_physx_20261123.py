"""Bake a buoyant upright barrier that reaches the top of a vertical guide.

Run in Kit with omni.physx. Hydrostatic force uses an approximate mean-water
height, not a fluid solver or displacement from the visible ocean shader.
"""
import json, math, traceback
from pathlib import Path
from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools
import carb, omni.physx, omni.kit.app

FOLDER=Path(__file__).resolve().parent
TRACE=FOLDER/'upright_barrier_physx_trace_20261123.json'
RESULT=FOLDER/'upright_barrier_physx_run_20261123.txt'
KEYS=((0,0.),(160,9.144),(320,18.288),(480,33.528),(640,54.864),(800,79.248),(960,103.632),(1120,134.112),(1240,134.112))
DT=1/60.; WIDTH=300.; HEIGHT=180.; DEPTH=60.; MASS=1620.; GRAVITY=981.; DENSITY=.001; DAMP=4000.

def rise(t):
    for (a,x),(b,y) in zip(KEYS,KEYS[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return KEYS[-1][1]

lines=[]
def log(x):lines.append(str(x));print('UPRIGHT:',x,flush=True)
sim=None
try:
    stage=Usd.Stage.CreateInMemory();UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01);UsdPhysics.SetStageKilogramsPerUnit(stage,1.)
    world=UsdGeom.Xform.Define(stage,'/World');stage.SetDefaultPrim(world.GetPrim())
    scene=UsdPhysics.Scene.Define(stage,'/World/Physics');scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0,-1,0));scene.CreateGravityMagnitudeAttr().Set(GRAVITY)
    panel=UsdGeom.Cube.Define(stage,'/World/Barrier');panel.CreateSizeAttr(1.);panel.AddTranslateOp().Set(Gf.Vec3d(0));panel.AddScaleOp().Set(Gf.Vec3f(WIDTH,HEIGHT,DEPTH))
    body=UsdPhysics.RigidBodyAPI.Apply(panel.GetPrim());body.CreateVelocityAttr().Set(Gf.Vec3f(0));body.CreateAngularVelocityAttr().Set(Gf.Vec3f(0));UsdPhysics.MassAPI.Apply(panel.GetPrim()).CreateMassAttr().Set(MASS);UsdPhysics.CollisionAPI.Apply(panel.GetPrim())
    joint=UsdPhysics.PrismaticJoint.Define(stage,'/World/VerticalGuide');joint.CreateBody1Rel().SetTargets([panel.GetPath()]);joint.CreateAxisAttr().Set('Y');joint.CreateLowerLimitAttr().Set(-30.);joint.CreateUpperLimitAttr().Set(20.)
    sid=UsdUtils.StageCache.Get().Insert(stage).ToLongInt();pid=PhysicsSchemaTools.sdfPathToInt('/World/Barrier')
    sim=omni.physx.get_physx_simulation_interface();phys=omni.physx.get_physx_interface()
    if not sim.attach_stage(sid):raise RuntimeError('Could not attach physics stage')
    def pose():
        d=phys.get_rigidbody_transformation('/World/Barrier')
        if not d.get('ret_val'):raise RuntimeError('Barrier transform unavailable: '+str(d))
        return tuple(float(v) for v in d['position']),tuple(float(v) for v in d['rotation'])
    heights=[];lateral=0.;rotation=0.;maxspeed=0.;previous=None
    for frame in range(1241):
        p,q=pose();x,y,z=p;heights.append(y);lateral=max(lateral,abs(x),abs(z));rotation=max(rotation,abs(q[0]),abs(q[1]),abs(q[2]))
        if frame==1240:break
        velocity=(y-previous)/DT if previous is not None else 0.;previous=y;maxspeed=max(maxspeed,abs(velocity))
        surface=rise(frame);sub=max(0.,min(HEIGHT,surface-(y-HEIGHT/2)))
        water_velocity=(rise(frame+1)-rise(frame))/DT
        force=max(0.,DENSITY*WIDTH*DEPTH*GRAVITY*sub-DAMP*(velocity-water_velocity))
        sim.apply_force_at_pos(sid,pid,carb.Float3(0.,force,0.),carb.Float3(x,y,z))
        sim.simulate(DT,frame*DT);sim.fetch_results()
    water_over=[rise(t)-(h+90.) for t,h in enumerate(heights)]
    first=next((i for i,v in enumerate(water_over) if v>0.),None)
    log('height %.3f..%.3f cm, lateral %.6f cm, max speed %.3f cm/s'%(min(heights),max(heights),lateral,maxspeed))
    log('water over crest first frame %s, final %.3f cm'%(first,water_over[-1]))
    assert len(heights)==1241 and all(math.isfinite(v) for v in heights)
    assert lateral<.1 and rotation<.001,'Vertical guide failed'
    assert 19.<max(heights)<22. and abs(heights[-1]-20.)<2.,'Guide upper stop failed'
    assert first is not None and 850<first<1100 and 20<water_over[-1]<28,'Overtopping threshold failed'
    assert maxspeed<100.,'Excessive barrier speed'
    data={'fps':60,'water_keys_cm':KEYS,'barrier_cm':[WIDTH,HEIGHT,DEPTH],'mass_kg':MASS,'initial_center_below_water_cm':0.,'guide':'PhysX prismatic joint, Y-axis, upper stop 20 cm','samples_height_cm_relative_to_start':heights,'first_overtop_frame':first,'final_overtop_cm':water_over[-1],'note':'PhysX guided rigid barrier with approximate hydrostatic buoyancy. Overflow visuals are separate and not a fluid solve.'}
    TRACE.write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
    log('PASS 1241 PhysX poses with guide stop and mean-water overtopping')
except Exception:
    log('FAIL\n'+traceback.format_exc())
finally:
    if sim:
        try:sim.detach_stage()
        except Exception:pass
    RESULT.write_text('\n'.join(lines),encoding='utf-8');omni.kit.app.get_app().post_quit()
