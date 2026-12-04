"""Fade the large monthly display through dark and aim the visitor at the kiosk.

Run once with playback paused. Existing month keys, standing animation,
water, lighting and the small kiosk display are preserved.
"""
from pathlib import Path
import math,bisect
from pxr import Usd,UsdGeom,UsdShade,UsdSkel,Sdf,Gf,Vt

ROOT='/World/Present_Water_Story_2026'
BOARD=ROOT+'/Floating_Display'
KIOSK=ROOT+'/Podium_And_Kiosk_2026/Pavement_Kiosk'
LOOKS=ROOT+'/Legible_Screens_And_Standing_2026/Looks'
MARK=ROOT+'/Smooth_Graph_And_Gaze_2026'
PERSON='/Present_Casual_Pedestrians_2026/Walker_01_male'
READINGS='/World/Present_Digital_Glass_Wall'

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('The graph fade and gaze adjustment is already present.')
    board=stage.GetPrimAtPath(BOARD);kiosk=stage.GetPrimAtPath(KIOSK);actor=stage.GetPrimAtPath(PERSON+'/Character');anim=UsdSkel.Animation(stage.GetPrimAtPath(PERSON+'/WalkAnimation'))
    readings=[stage.GetPrimAtPath(READINGS+'/Reading_%02d'%i) for i in range(11)];screens=[stage.GetPrimAtPath(BOARD+'/Readable_graph_%02d'%i) for i in range(11)]
    textures=[UsdShade.Shader(stage.GetPrimAtPath(LOOKS+'/graph_%02d/Texture'%i)) for i in range(11)]
    if not all([board,kiosk,actor,anim]+readings+screens+textures):raise RuntimeError('The readable graph or standing visitor is missing. Run the preceding display update first.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660:raise RuntimeError('The scene timeline differs from the existing 2026 animation.')
    vis=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings];frames=sorted(set(t for a in vis for t in a.GetTimeSamples()))
    if len(frames)!=11 or any([j for j,a in enumerate(vis) if a.Get(Usd.TimeCode(t))!='invisible']!=[i] for i,t in enumerate(frames)):raise RuntimeError('The existing monthly timing is unexpected.')
    for p,sh in zip(screens,textures):
        op=sh.GetInput('scale')
        if op and (op.GetAttr().GetTimeSamples() or op.HasConnectedSource()):raise RuntimeError('A graph texture already has brightness animation or a connected scale.')
        if not UsdGeom.Mesh(p).GetPointsAttr().Get():raise RuntimeError('A graph image has no geometry.')
    stage.Load(actor.GetPath());roots=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)];skels=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
    if len(roots)!=1 or len(skels)!=1:raise RuntimeError('Could not load the visitor skeleton.')
    joint_names=anim.GetJointsAttr().Get();ids={str(j).split('/')[-1]:i for i,j in enumerate(joint_names)} if joint_names else {}
    if any(n not in ids for n in ('Head','NeckTwist02','L_Eye','R_Eye')):raise RuntimeError('The visitor rig lacks the expected head or eye joints.')
    ar=anim.GetRotationsAttr();ts=ar.GetTimeSamples()
    if not ts or any(float(t) not in ts for t in range(222,661,12)):raise RuntimeError('The standing motion has unexpected timing.')
    saved={t:Vt.QuatfArray(ar.Get(Usd.TimeCode(t))) for t in ts if t>=180}
    cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate);sq=cache.GetSkelQuery(UsdSkel.Skeleton(skels[0]))
    if not sq:raise RuntimeError('Could not evaluate the visitor skeleton.')
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        # A stationary, dark panel covers the old graph while the new image
        # fades. Only one month image is visible at a time, avoiding ghosted text.
        mat=UsdShade.Material.Define(stage,MARK+'/Dark_Background');sh=UsdShade.Shader.Define(stage,MARK+'/Dark_Background/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.003,.008,.015));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.003,.008,.015));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(1.0);mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
        panel=UsdGeom.Cube.Define(stage,BOARD+'/Graph_Fade_Background');panel.CreateSizeAttr(1.0);panel.AddTranslateOp().Set(Gf.Vec3d(0,252,19.3));panel.AddScaleOp().Set(Gf.Vec3f(400,230,.4));UsdShade.MaterialBindingAPI.Apply(panel.GetPrim()).Bind(mat)
        fade=min(5.0,min(frames[i+1]-frames[i] for i in range(10))/4.0)
        for i,(p,sh) in enumerate(zip(screens,textures)):
            # Scale texture RGB itself: unlike material transparency, this
            # leaves the image opaque and also dims its emissive text.
            a=sh.CreateInput('scale',Sdf.ValueTypeNames.Float4).GetAttr();a.Set(Gf.Vec4f(.04,.04,.04,1.0))
            start=frames[i];end=frames[i+1] if i<10 else stage.GetEndTimeCode()
            keys=((start,.04),(start+fade*.3,.24),(start+fade*.7,.80),(start+fade,1.),(end-fade,1.),(end-fade*.7,.80),(end-fade*.3,.24),(end,.04))
            for t,value in keys:a.Set(Gf.Vec4f(value,value,value,1.0),Usd.TimeCode(t))
        # Aim the head using actual eye, neck and screen positions. Evaluate a
        # bounded set of local rotations every 12 time codes, then interpolate
        # the corrections over the full standing animation.
        controls=[(180.0,0.0,0.0)];lastx=lasty=0.0
        def rotation(axis,angle):return Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),float(angle)).GetQuat())
        for t in range(222,661,12):
            tc=Usd.TimeCode(t);base=saved[float(t)];xf=UsdGeom.XformCache(tc);skelworld=xf.GetLocalToWorldTransform(skels[0]);target=xf.GetLocalToWorldTransform(kiosk).Transform(Gf.Vec3d(0,150,10))
            def score(x,y):
                q=Vt.QuatfArray(base);q[ids['Head']]=q[ids['Head']]*rotation((1,0,0),x)*rotation((0,1,0),y);ar.Set(q,tc)
                mats=sq.ComputeJointSkelTransforms(tc)
                def at(name):return(mats[ids[name]]*skelworld).ExtractTranslation()
                eyes=(at('L_Eye')+at('R_Eye'))/2
                # This ActorCore head rig's local +Z is the face-forward axis.
                # Unlike neck-to-eye offsets, it follows actual head rotation.
                head_matrix=mats[ids['Head']]*skelworld
                forward=head_matrix.TransformDir(Gf.Vec3d(0,0,1));direction=target-eyes
                if forward.GetLength()<1e-5 or direction.GetLength()<1e-5:return 1e6
                forward.Normalize();direction.Normalize();angle=math.degrees(math.acos(max(-1.,min(1.,Gf.Dot(forward,direction)))))
                return angle+.08*math.hypot(x-lastx,y-lasty)
            candidates=[(score(x,y),x,y) for x in (-40,-20,0,20,40) for y in (-40,-20,0,20,40)]
            _,bx,by=min(candidates)
            finer=[(score(x,y),x,y) for x in (max(-40,bx-10),bx,min(40,bx+10)) for y in (max(-40,by-10),by,min(40,by+10))]
            _,lastx,lasty=min(finer);controls.append((float(t),float(lastx),float(lasty)))
        ctimes=[v[0] for v in controls]
        for t,base in saved.items():
            index=bisect.bisect_right(ctimes,t);lo=controls[max(0,index-1)];hi=controls[min(index,len(controls)-1)];u=0 if hi[0]==lo[0] else (t-lo[0])/(hi[0]-lo[0]);x=lo[1]*(1-u)+hi[1]*u;y=lo[2]*(1-u)+hi[2]*u
            q=Vt.QuatfArray(base);q[ids['Head']]=q[ids['Head']]*rotation((1,0,0),x)*rotation((0,1,0),y);ar.Set(q,Usd.TimeCode(t))
        stage.GetPrimAtPath(MARK).CreateAttribute('userProperties:notes',Sdf.ValueTypeNames.String,custom=True).Set('Graph fades through a dark screen between monthly images to prevent overlapping text. Head rotation aims toward the kiosk screen while the existing standing motion stays intact.')
    except Exception as exc:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('The large graph now fades through dark between months, avoiding overlapping text.')
    print('The visitor head is directed toward the kiosk while his standing motion remains. Play and review before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage())
