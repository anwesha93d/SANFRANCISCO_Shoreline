"""Bake a vertically guided floating barrier using CPU PhysX.

Run in Kit with omni.physx; the animated ocean's height is an input to a
hydrostatic force model, not a simulated fluid. The visible waves are not
sampled; a small analytical oscillation is used for illustration.
"""
import json, math, traceback
from pathlib import Path
from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools
import carb, omni.physx, omni.kit.app

FOLDER=Path(__file__).resolve().parent
TRACE=FOLDER/'floating_barrier_physx_trace_20261123.json'
RESULT=FOLDER/'floating_barrier_physx_run_20261123.txt'
KEYS=((0,0.),(160,9.144),(320,18.288),(480,33.528),(640,54.864),(800,79.248),(960,103.632),(1120,134.112),(1240,134.112))
DT=1/60.; WIDTH=500.; HEIGHT=90.; DEPTH=60.; MASS=1350.; GRAVITY=981.; DENSITY=.001; DAMP=3000.

def water(t):
    for (a,x),(b,y) in zip(KEYS,KEYS[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return KEYS[-1][1]

def wave(t):return 1.5*math.sin(t*2*math.pi/180.)

lines=[]
def log(x):lines.append(str(x));print('BARRIER:',x,flush=True)
sim=None
try:
    stage=Usd.Stage.CreateInMemory();UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01);UsdPhysics.SetStageKilogramsPerUnit(stage,1.)
    world=UsdGeom.Xform.Define(stage,'/World');stage.SetDefaultPrim(world.GetPrim())
    physics=UsdPhysics.Scene.Define(stage,'/World/Physics');physics.CreateGravityDirectionAttr().Set(Gf.Vec3f(0,-1,0));physics.CreateGravityMagnitudeAttr().Set(GRAVITY)
    panel=UsdGeom.Cube.Define(stage,'/World/Barrier');panel.CreateSizeAttr(1.);panel.AddTranslateOp().Set(Gf.Vec3d(0));panel.AddScaleOp().Set(Gf.Vec3f(WIDTH,HEIGHT,DEPTH))
    body=UsdPhysics.RigidBodyAPI.Apply(panel.GetPrim());body.CreateVelocityAttr().Set(Gf.Vec3f(0));body.CreateAngularVelocityAttr().Set(Gf.Vec3f(0));UsdPhysics.MassAPI.Apply(panel.GetPrim()).CreateMassAttr().Set(MASS);UsdPhysics.CollisionAPI.Apply(panel.GetPrim())
    joint=UsdPhysics.PrismaticJoint.Define(stage,'/World/VerticalGuide');joint.CreateBody1Rel().SetTargets([panel.GetPath()]);joint.CreateAxisAttr().Set('Y');joint.CreateLowerLimitAttr().Set(-60.);joint.CreateUpperLimitAttr().Set(210.)
    sid=UsdUtils.StageCache.Get().Insert(stage).ToLongInt();pid=PhysicsSchemaTools.sdfPathToInt('/World/Barrier')
    sim=omni.physx.get_physx_simulation_interface();phys=omni.physx.get_physx_interface()
    if not sim.attach_stage(sid):raise RuntimeError('Could not attach physics stage')
    def pose():
        d=phys.get_rigidbody_transformation('/World/Barrier')
        if not d.get('ret_val'):raise RuntimeError('Barrier transform unavailable: '+str(d))
        return tuple(float(v) for v in d['position']),tuple(float(v) for v in d['rotation'])
    heights=[]; lateral=0.;rotation_error=0.;speed_max=0.;previous=None
    for frame in range(1241):
        position,rotation=pose();x,y,z=position;heights.append(y)
        lateral=max(lateral,abs(x),abs(z));rotation_error=max(rotation_error,abs(rotation[0]),abs(rotation[1]),abs(rotation[2]))
        if frame==1240:break
        velocity=(y-previous)/DT if previous is not None else 0.;previous=y;speed_max=max(speed_max,abs(velocity))
        surface=water(frame)+wave(frame);sub=max(0.,min(HEIGHT,surface-(y-HEIGHT/2)))
        water_velocity=((water(frame+1)+wave(frame+1))-surface)/DT
        force=max(0.,DENSITY*WIDTH*DEPTH*GRAVITY*sub-DAMP*(velocity-water_velocity))
        sim.apply_force_at_pos(sid,pid,carb.Float3(0.,force,0.),carb.Float3(x,y,z))
        sim.simulate(DT,frame*DT);sim.fetch_results()
    log('ranges y %.3f..%.3f, lateral %.6f, quaternion vector %.6f, speed %.3f'%(min(heights),max(heights),lateral,rotation_error,speed_max))
    assert len(heights)==1241 and all(math.isfinite(v) for v in heights)
    assert lateral<.1 and rotation_error<.001,'Vertical guide failed to constrain lateral motion or rotation'
    assert abs(heights[-1]-water(1240))<4.,'Barrier failed to follow rising water'
    assert speed_max<100.,'Excessive barrier speed'
    assert all(-60.<y<210. for y in heights),'Barrier hit guide limits'
    # Exercise the joint, not merely a vertical-only load: an off-centre
    # sideways force would translate and rotate an unconstrained rigid body.
    # This diagnostic runs after the authored 1241-sample trajectory.
    lateral_probe=0.; angle_probe=0.
    for i in range(10):
        p,_=pose()
        sim.apply_force_at_pos(sid,pid,carb.Float3(200000.,0.,0.),carb.Float3(p[0],p[1]+30.,p[2]))
        sim.simulate(DT,(1240+i)*DT);sim.fetch_results()
        p,q=pose();lateral_probe=max(lateral_probe,abs(p[0]),abs(p[2]));angle_probe=max(angle_probe,abs(q[0]),abs(q[1]),abs(q[2]))
    assert lateral_probe<.1 and angle_probe<.001,'The guide failed under a lateral off-centre load'
    log('PASS guide off-centre force probe: lateral %.6f cm, quaternion vector %.6f'%(lateral_probe,angle_probe))
    data={'fps':60,'water_keys_cm':KEYS,'barrier_cm':[WIDTH,HEIGHT,DEPTH],'mass_kg':MASS,'density_water_kg_m3':1000.,'guide':'PhysX prismatic joint, world Y, stops -60 to +210 cm','samples_height_cm_relative_to_start':heights,'note':'PhysX rigid panel with Y-axis prismatic joint and hydrostatic force from the scene mean water curve; 1.5 cm analytical wave, no simulated fluid or water-shader coupling.'}
    TRACE.write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
    log('PASS 1241 guided samples, final rise %.3f cm, water %.3f cm'%(heights[-1],water(1240)))
except Exception:
    log('FAIL\n'+traceback.format_exc())
finally:
    if sim:
        try:sim.detach_stage()
        except Exception:pass
    RESULT.write_text('\n'.join(lines),encoding='utf-8');omni.kit.app.get_app().post_quit()
