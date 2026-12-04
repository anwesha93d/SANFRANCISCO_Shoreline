"""Reverse the existing sailboat course and place two standing passengers aboard."""
from pathlib import Path
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdSkel

BOAT='/World/Present_Shore_Life_2026/Sailboat'
GROUP=BOAT+'/Sailboat_Passengers_2026'
SPECS=(
 ('Passenger_01','/Present_Casual_Pedestrians_2026/Walker_01_male/Character','Party_M_0001','mobile_stand_m.usd',(-165.,0.,-48.),165.),
 ('Passenger_02','/Present_Casual_Pedestrians_2026/Walker_02_female/CasualCharacter','Business_F_0002','corridor_idle-b_f.usd',(135.,0.,48.),160.),
)

def standing_clip(project,folder,name):
    path=project/'assets'/'Present_Pedestrians'/folder/'Motion'/name
    if not path.is_file(): raise RuntimeError('Standing animation is missing: '+str(path))
    clipstage=Usd.Stage.Open(str(path),load=Usd.Stage.LoadAll)
    clips=[UsdSkel.Animation(p) for p in clipstage.Traverse() if p.IsA(UsdSkel.Animation)] if clipstage else []
    if len(clips)!=1: raise RuntimeError('Could not read standing animation: '+str(path))
    clip=clips[0]; attrs=(clip.GetTranslationsAttr(),clip.GetRotationsAttr(),clip.GetScalesAttr())
    times=attrs[1].GetTimeSamples()
    if not clip.GetJointsAttr().Get() or len(times)<10 or any(a.Get(Usd.TimeCode(times[0])) is None for a in attrs): raise RuntimeError('Standing animation is incomplete: '+str(path))
    return clipstage,clip,attrs,times

def skin_info(stage,actor):
    roots=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)]
    skels=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
    meshes=[p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh)]
    if len(roots)!=1 or len(skels)!=1 or not meshes: raise RuntimeError('A passenger model could not be loaded.')
    return roots[0],skels[0],meshes

def skin_bounds(stage,boat,root,skel,meshes,t):
    tc=Usd.TimeCode(t);cache=UsdSkel.Cache();cache.Populate(UsdSkel.Root(root),Usd.PrimDefaultPredicate)
    sq=cache.GetSkelQuery(UsdSkel.Skeleton(skel));transforms=sq.ComputeSkinningTransforms(tc) if sq else None
    if transforms is None: raise RuntimeError('Could not evaluate a passenger skeleton.')
    xf=UsdGeom.XformCache(tc);inv=xf.GetLocalToWorldTransform(boat).GetInverse();lo=Gf.Vec3d(float('inf'));hi=Gf.Vec3d(float('-inf'));found=False
    for p in meshes:
        mesh=UsdGeom.Mesh(p);orig=mesh.GetPointsAttr().Get(tc);query=cache.GetSkinningQuery(p)
        if not orig or not query: continue
        pts=type(orig)(orig)
        if not query.ComputeSkinnedPoints(transforms,pts,tc): raise RuntimeError('Could not evaluate passenger pose.')
        matrix=xf.GetLocalToWorldTransform(p)*inv
        for point in pts:
            v=matrix.Transform(point);lo=Gf.Vec3d(*(min(lo[i],v[i]) for i in range(3)));hi=Gf.Vec3d(*(max(hi[i],v[i]) for i in range(3)))
        found=True
    if not found: raise RuntimeError('Could not evaluate passenger geometry.')
    return lo,hi

def run(stage):
    if not stage: raise RuntimeError('Open the Present scene first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Set the Present USD root layer as the Edit Target.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode())!=(0,660): raise RuntimeError('The existing timeline has changed; no changes made.')
    boat=stage.GetPrimAtPath(BOAT)
    if not boat: raise RuntimeError('The sailboat was not found.')
    if stage.GetPrimAtPath(GROUP): raise RuntimeError('The passengers have already been added.')
    move=boat.GetAttribute('xformOp:translate');yaw=boat.GetAttribute('xformOp:rotateY');scale=boat.GetAttribute('xformOp:scale')
    keys=move.GetTimeSamples() if move else []
    if len(keys)<20 or not yaw or not yaw.GetTimeSamples() or not scale: raise RuntimeError('The existing sailboat route was not found.')
    boat_scale=scale.Get()[0]
    if not .65<boat_scale<.75 or abs(keys[0])>1e-4 or abs(keys[-1]-660)>1e-4: raise RuntimeError('The sailboat scale or timeline differs from the expected scene.')
    old_moves={t:move.Get(Usd.TimeCode(t)) for t in keys};old_yaw={t:float(yaw.Get(Usd.TimeCode(t))) for t in keys}
    clips=[]
    for _,source,folder,filename,_,_ in SPECS:
        actor=stage.GetPrimAtPath(source)
        if not actor: raise RuntimeError('The existing passenger model is missing: '+source)
        stage.Load(actor.GetPath());root,skel,meshes=skin_info(stage,actor)
        c=standing_clip(project,folder,filename)
        if UsdSkel.Skeleton(skel).GetJointsAttr().Get()!=c[1].GetJointsAttr().Get(): raise RuntimeError('The passenger and standing animation do not match: '+source)
        clips.append(c)
    snapshot=layer.ExportToString()
    try:
        last_heading=None
        for t in keys:
            source_t=(330.0-t)%660.0
            # Read from the pre-edit samples, rather than from values being overwritten.
            if source_t not in old_moves: raise RuntimeError('The sailboat route samples are not evenly spaced.')
            p=old_moves[source_t]; current=old_moves[t]
            move.Set(type(current)(p[0],current[1],p[2]),Usd.TimeCode(t))
            heading=old_yaw[source_t]+180.
            if last_heading is not None: heading=last_heading+(heading-last_heading+180)%360-180
            yaw.Set(float(heading),Usd.TimeCode(t));last_heading=heading
        move.Set(move.Get(Usd.TimeCode(0)));yaw.Set(float(yaw.Get(Usd.TimeCode(0))))
        UsdGeom.Xform.Define(stage,GROUP)
        for (name,source,folder,filename,position,height),(_,clip,attrs,times) in zip(SPECS,clips):
            path=GROUP+'/'+name;person=UsdGeom.Xform.Define(stage,path);translate=person.AddTranslateOp();translate.Set(Gf.Vec3d(*position));person.AddRotateYOp().Set(0.0);size=person.AddScaleOp();size.Set(Gf.Vec3f(1))
            actor=UsdGeom.Xform.Define(stage,path+'/Model').GetPrim();actor.GetReferences().AddInternalReference(Sdf.Path(source));stage.Load(actor.GetPath())
            root,skel,meshes=skin_info(stage,actor)
            if UsdSkel.Skeleton(skel).GetJointsAttr().Get()!=clip.GetJointsAttr().Get(): raise RuntimeError('Passenger skeleton changed when copied.')
            animation=UsdSkel.Animation.Define(stage,path+'/StandingMotion');animation.CreateJointsAttr().Set(clip.GetJointsAttr().Get())
            out=(animation.CreateTranslationsAttr(),animation.CreateRotationsAttr(),animation.CreateScalesAttr())
            UsdSkel.BindingAPI.Apply(skel).CreateAnimationSourceRel().SetTargets([animation.GetPath()])
            duration=min(180.,float(times[-1]-times[0]));offset=float(times[0])
            for t in range(0,661,6):
                u=offset+duration*(.5-.5*math.cos(2*math.pi*3*t/660.))
                for dst,src in zip(out,attrs):
                    value=src.Get(Usd.TimeCode(u))
                    if value is None: raise RuntimeError('A standing pose could not be read.')
                    dst.Set(value,Usd.TimeCode(t))
            for a in out:a.Set(a.Get(Usd.TimeCode(0)))
            lo,hi=skin_bounds(stage,boat,root,skel,meshes,0);h=hi[1]-lo[1]
            if not 100<h<400: raise RuntimeError('A passenger has an unexpected size.')
            factor=height/(boat_scale*h);size.Set(Gf.Vec3f(factor))
            # Align the evaluated feet to the boat's deck. The small changes in
            # the real standing clips are re-grounded throughout the animation.
            for t in range(0,661,30):
                lo,hi=skin_bounds(stage,boat,root,skel,meshes,t)
                current=translate.Get(Usd.TimeCode(t));translate.Set(Gf.Vec3d(position[0],current[1]+56.-lo[1],position[2]),Usd.TimeCode(t))
            translate.Set(translate.Get(Usd.TimeCode(0)))
        boat.CreateAttribute('userProperties:course',Sdf.ValueTypeNames.String,custom=True).Set('Reversed illustrative course on the camera-facing side of the bridge; boat height remains tied to the existing water animation.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot): raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('The sailboat now starts from the opposite end and travels in the opposite direction.')
    print('Two passengers use the scene character models and standing motions; they move with the boat.')
    print('Play and review the full route before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback before running this script.')
    run(omni.usd.get_context().get_stage())
