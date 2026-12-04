"""Bake a PhysX rigid-body boat under approximate buoyancy and mooring forces.

Run only inside Kit headless with omni.physx enabled. The ocean shader does not
provide displacement data; an illustrative analytical wave supplies forcing.
"""
import math, json, traceback
from pathlib import Path
from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysicsSchemaTools
import carb, omni.physx, omni.kit.app

FOLDER=Path(__file__).resolve().parent
TRACE=FOLDER/'moored_boat_physx_trace_20261123.json'
RESULT=FOLDER/'moored_boat_physx_test_20261123.txt'
KEYS=((0,0.),(160,9.144),(320,18.288),(480,33.528),(640,54.864),(800,79.248),(960,103.632),(1120,134.112),(1240,134.112))
DT=1./60.; MASS=240.; GRAVITY=981.; DENSITY=.001; AREA=4000.; DAMP=95.
ANCHOR=Gf.Vec3d(-260,-310,0); ROPE=450.; STIFFNESS=700.; ROPE_DAMP=220.
OFFSETS=(Gf.Vec3d(-105,-22,-38),Gf.Vec3d(-105,-22,38),Gf.Vec3d(105,-22,-38),Gf.Vec3d(105,-22,38))

def water(frame):
    for (ta,a),(tb,b) in zip(KEYS,KEYS[1:]):
        if frame<=tb:return a+(b-a)*(frame-ta)/(tb-ta)
    return KEYS[-1][1]

def wave(frame,x,z):
    return 5.*math.sin(frame*2*math.pi/180.+x/210.+z/170.)+2.*math.sin(frame*2*math.pi/103.-x/130.)

def clamp(v,lo,hi):return max(lo,min(hi,v))

lines=[]
def log(value):lines.append(str(value));print('BOAT:',value,flush=True)
sim=None
try:
    stage=Usd.Stage.CreateInMemory();UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01);UsdPhysics.SetStageKilogramsPerUnit(stage,1.)
    root=UsdGeom.Xform.Define(stage,'/World');stage.SetDefaultPrim(root.GetPrim())
    scene=UsdPhysics.Scene.Define(stage,'/World/Physics');scene.CreateGravityDirectionAttr().Set(Gf.Vec3f(0,-1,0));scene.CreateGravityMagnitudeAttr().Set(GRAVITY)
    hull=UsdGeom.Cube.Define(stage,'/World/Hull');hull.CreateSizeAttr(1.);tr=hull.AddTranslateOp();tr.Set(Gf.Vec3d(0,7,0));hull.AddScaleOp().Set(Gf.Vec3f(300,44,120))
    body=UsdPhysics.RigidBodyAPI.Apply(hull.GetPrim());v=body.CreateVelocityAttr();v.Set(Gf.Vec3f(0));a=body.CreateAngularVelocityAttr();a.Set(Gf.Vec3f(0));UsdPhysics.MassAPI.Apply(hull.GetPrim()).CreateMassAttr().Set(MASS);UsdPhysics.CollisionAPI.Apply(hull.GetPrim())
    sid=UsdUtils.StageCache.Get().Insert(stage).ToLongInt();pid=PhysicsSchemaTools.sdfPathToInt('/World/Hull')
    sim=omni.physx.get_physx_simulation_interface();phys=omni.physx.get_physx_interface()
    if not sim.attach_stage(sid):raise RuntimeError('Could not attach PhysX stage.')
    def pose():
        d=phys.get_rigidbody_transformation('/World/Hull')
        if not d.get('ret_val'):raise RuntimeError('Body transform unavailable: '+str(d))
        p=Gf.Vec3d(*d['position']);r=d['rotation']
        # PhysX API returns quaternion x,y,z,w.
        q=Gf.Quatd(float(r[3]),Gf.Vec3d(float(r[0]),float(r[1]),float(r[2])))
        return p,q
    log('raw initial pose '+str(phys.get_rigidbody_transformation('/World/Hull')))
    positions=[];maxspeed=0.;max_tension=0.;lastpoints=None;lastp=None
    for frame in range(1241):
        pos,quat=pose();positions.append([float(v) for v in pos]+[float(quat.GetReal())]+[float(v) for v in quat.GetImaginary()])
        if frame==1240:break
        rotation=Gf.Rotation(quat);points=[pos+rotation.TransformDir(offset) for offset in OFFSETS]
        if lastpoints is None:lastpoints=points
        velocity=(pos-lastp)/DT if lastp is not None else Gf.Vec3d(0)
        maxspeed=max(maxspeed,velocity.GetLength());lastp=pos
        for p,old in zip(points,lastpoints):
            surface=water(frame)+wave(frame,p[0],p[2]);sub=clamp(surface-p[1],0.,45.)
            relative=(p[1]-old[1])/DT-(water(frame+1)-water(frame))/DT
            f=max(0.,DENSITY*AREA*GRAVITY*sub-DAMP*relative)
            sim.apply_force_at_pos(sid,pid,carb.Float3(0.,f,0.),carb.Float3(*p))
        lastpoints=points
        tether=rotation.TransformDir(Gf.Vec3d(-125,0,0))+pos-ANCHOR
        length=tether.GetLength();direction=tether/length
        stretch=max(0.,length-ROPE);tension=max(0.,STIFFNESS*stretch+ROPE_DAMP*Gf.Dot(velocity,direction)) if stretch>0 else 0.
        max_tension=max(max_tension,tension)
        force=-direction*tension-velocity*95.
        # A mild horizontal current makes the tether response visible.
        force+=Gf.Vec3d(23000.*math.sin(frame*2*math.pi/420.),0,11000.*math.sin(frame*2*math.pi/310.))
        attach=pos+rotation.TransformDir(Gf.Vec3d(-125,0,0))
        sim.apply_force_at_pos(sid,pid,carb.Float3(*force),carb.Float3(*attach))
        sim.simulate(DT,frame*DT);sim.fetch_results()
    log('RANGES x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f max speed %.1f tension %.1f' %(min(r[0] for r in positions),max(r[0] for r in positions),min(r[1] for r in positions),max(r[1] for r in positions),min(r[2] for r in positions),max(r[2] for r in positions),maxspeed,max_tension))
    assert all(math.isfinite(v) for row in positions for v in row)
    assert abs(positions[-1][1]-water(1240))<40., 'Boat does not follow rising water'
    assert maxspeed<350., 'Excessive speed'
    assert max_tension>1000., 'Mooring did not become taut'
    assert max(abs(row[0]) for row in positions)<400. and max(abs(row[2]) for row in positions)<400., 'Excess drift'
    data={'fps':60,'water_keys_cm':KEYS,'mass_kg':MASS,'anchor_cm':list(ANCHOR),'rope_length_cm':ROPE,'hull_cm':[300,44,120],'samples_cm_quat_wxyz':positions,'note':'Rigid hull integrated by PhysX; four point-sampled hydrostatic forces, analytical waves, tension-only spring-damper tether, current and drag. No fluid simulation or coupling to visual water shader.'}
    TRACE.write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
    log('PASS 1241 poses, rise %.2f cm, max speed %.1f cm/s, max tether force %.1f, endpoint %s'%(positions[-1][1]-positions[0][1],maxspeed,max_tension,positions[-1][:3]))
except Exception:
    log('FAIL\n'+traceback.format_exc())
finally:
    if sim:
        try:sim.detach_stage()
        except Exception:pass
    RESULT.write_text('\n'.join(lines),encoding='utf-8');omni.kit.app.get_app().post_quit()
