"""Rework the existing three pedestrians and add two continuous walkers.

The update acts only on the named pedestrian group.  It never saves the
Composer stage. Paths are illustrative and are not a physics simulation.
"""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
import json, math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdSkel

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
GROUP=Sdf.Path('/Waterfront_Pedestrian_Preview')
MARKER='userProperties:continuousFiveWalkers20261122'
ASSET_DIR=FOLDER/'people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore'
ASSETS={
 'male':ASSET_DIR/'Party_M_0001/party-m-0001.usd',
 'female':ASSET_DIR/'Business_F_0002/business-f-0002.usd',
 'uniform_male':ASSET_DIR/'Uniform_M_0001/uniform_m_0001.usd',
 'uniform_female':ASSET_DIR/'Uniform_F_0001/uniform_f_0001.usd',
}
CLIPS={
 'male':(FOLDER/'routes_retarget_export.usdc',FOLDER/'people_assets/ground_male.json'),
 'female':(FOLDER/'female_distinct_walk.usdc',FOLDER/'people_assets/ground_female_distinct.json'),
 'uniform_male':(FOLDER/'people_assets/uniform_male_walk.usdc',FOLDER/'people_assets/ground_uniform_male.json'),
 'uniform_female':(FOLDER/'people_assets/uniform_female_walk.usdc',FOLDER/'people_assets/ground_uniform_female.json'),
}
OLD=('Person_01_male','Person_02_female','Person_03_male')
NEW=('Person_04_female','Person_05_female')
SPEC=('male','female','uniform_male','uniform_female','uniform_female')

def _load(name,path):
    spec=spec_from_file_location(name,str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing file: '+str(path))
    mod=module_from_spec(spec);spec.loader.exec_module(mod);return mod

def _clip(sex):
    clipfile,groundfile=CLIPS[sex]
    if not ASSETS[sex].is_file() or not clipfile.is_file() or not groundfile.is_file():
        raise RuntimeError('Character animation is missing: '+sex)
    source=Usd.Stage.Open(str(clipfile))
    anims=[p for p in source.Traverse() if p.IsA(UsdSkel.Animation)] if source else []
    if len(anims)!=1: raise RuntimeError('Unexpected walk clip for '+sex)
    anim=UsdSkel.Animation(anims[0]); joints=anim.GetJointsAttr().Get()
    if not joints or len(joints)<70: raise RuntimeError('Incomplete skeleton for '+sex)
    for attr in (anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()):
        for t in (1,8,16,24,32):
            v=attr.Get(Usd.TimeCode(t))
            if v is None or len(v)!=len(joints): raise RuntimeError('Incomplete walk sample for '+sex)
    with groundfile.open(encoding='utf-8') as f: ground=json.load(f)
    if len(ground)!=32 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in ground):
        raise RuntimeError('Invalid foot calibration for '+sex)
    asset=Usd.Stage.Open(str(ASSETS[sex]))
    skels=[p for p in asset.Traverse() if p.IsA(UsdSkel.Skeleton)] if asset else []
    if len(skels)!=1 or skels[0].GetAttribute('joints').Get()!=joints:
        raise RuntimeError('Walk does not match the '+sex+' skeleton.')
    return (source,anim,joints,ground)

def _ground(ground,phase):
    i=int(phase);u=phase-i
    return ground[i]*(1-u)+ground[i+1]*u

def _phases(route):
    """Choose an integer number of strides so the walking loop rejoins."""
    pts=route['positions'];dist=[0.]
    for a,b in zip(pts,pts[1:]):
        dist.append(dist[-1]+math.hypot(a[0]-b[0],a[2]-b[2]))
    total=dist[-1]
    if total<200.: raise RuntimeError('Pedestrian route is too short.')
    cycles=max(1,round(total/155.))
    return [(d/total*31.*cycles)%31. for d in dist]

def _person(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p or not p.IsA(UsdGeom.Xform): raise RuntimeError('Expected existing pedestrian: '+str(path))
    ops=UsdGeom.Xformable(p).GetOrderedXformOps()
    if [str(op.GetOpName()) for op in ops]!=['xformOp:translate','xformOp:rotateY']:
        raise RuntimeError('Unexpected pedestrian transform: '+str(path))
    attrs=[op.GetAttr() for op in ops]
    for attr in attrs:
        if attr.GetTimeSamples()!=list(map(float,range(1241))) or not attr.GetPropertyStack() or attr.GetPropertyStack()[0].layer!=stage.GetRootLayer():
            raise RuntimeError('Unexpected edits to '+str(attr.GetPath()))
    actor=stage.GetPrimAtPath(path.AppendChild('Character'))
    anim=stage.GetPrimAtPath(path.AppendChild('WalkAnimation'))
    if not actor or not anim or not anim.IsA(UsdSkel.Animation): raise RuntimeError('Pedestrian character or animation is missing.')
    for name in ('translations','rotations','scales'):
        a=anim.GetAttribute(name)
        if not a or a.GetTimeSamples()!=list(map(float,range(0,1241,2))) or not a.GetPropertyStack() or a.GetPropertyStack()[0].layer!=stage.GetRootLayer():
            raise RuntimeError('Unexpected edits to '+str(anim.GetPath())+'.'+name)
    return p,attrs,actor,UsdSkel.Animation(anim)

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer()!=root:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront scene.')
    group=stage.GetPrimAtPath(GROUP)
    if not group or group.GetAttribute(MARKER): raise RuntimeError('The original pedestrian group is missing or already updated.')
    if [p.GetName() for p in group.GetChildren()]!=list(OLD):
        raise RuntimeError('The original pedestrian group differs; no changes made.')
    people=[_person(stage,GROUP.AppendChild(n)) for n in OLD]
    # Ensure existing assets are exactly the previous people, not an unrelated reference.
    for (p,attrs,actor,anim),sex in zip(people,('male','female','male')):
        refs=actor.GetMetadata('references'); refs=refs.GetAppliedItems() if refs else []
        if len(refs)!=1 or str(ASSETS[sex]).replace('\\','/').lower()!=str(refs[0].assetPath).replace('\\','/').lower():
            raise RuntimeError('Existing pedestrian asset differs: '+str(p.GetPath()))
        if stage.GetPrimAtPath(p.GetPath().AppendChild('Character_Variant')):
            raise RuntimeError('The pedestrian already has an alternate appearance.')
        targets=[x for x in Usd.PrimRange(actor) if x.IsA(UsdSkel.Skeleton)]
        if len(targets)!=1 or UsdSkel.BindingAPI(targets[0]).GetAnimationSourceRel().GetTargets()!=[anim.GetPath()]:
            raise RuntimeError('Unexpected pedestrian skeletal binding: '+str(p.GetPath()))
    routes=_load('five_continuous_routes',FOLDER/'pedestrian_routes_continuous.py').routes(stage)
    if len(routes)!=5: raise RuntimeError('Expected five continuous routes.')
    clips={sex:_clip(sex) for sex in ASSETS}
    wardrobe=_load('pedestrian_outfit_variety',FOLDER/'pedestrian_outfit_variety.py')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'people':people,
            'routes':routes,'clips':clips,'wardrobe':wardrobe,'end':stage.GetEndTimeCode()}

def _bind_actor(stage,actor,anim,joints):
    skeletons=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
    if len(skeletons)!=1 or skeletons[0].GetAttribute('joints').Get()!=joints:
        raise RuntimeError('Pedestrian skeleton does not match its walking clip.')
    if not UsdSkel.BindingAPI.Apply(skeletons[0]).CreateAnimationSourceRel().SetTargets([anim.GetPath()]):
        raise RuntimeError('Could not bind the pedestrian gait.')

def _make_actor(stage,path,sex):
    actor=UsdGeom.Xform.Define(stage,path).GetPrim()
    if not actor.GetReferences().AddReference(str(ASSETS[sex]).replace('\\','/')):
        raise RuntimeError('Could not add '+sex+' character.')
    return actor

def _write_motion(route,actor_attrs,anim,clip,ground):
    trans,rotate=actor_attrs
    atr=anim.CreateTranslationsAttr(); ar=anim.CreateRotationsAttr(); asc=anim.CreateScalesAttr()
    phases=_phases(route)
    for t,(pos,heading,phase) in enumerate(zip(route['positions'],route['headings_degrees'],phases)):
        if not trans.Set(Gf.Vec3d(pos[0],pos[1]-_ground(ground,phase),pos[2]),Usd.TimeCode(t)):
            raise RuntimeError('Could not place a pedestrian.')
        if not rotate.Set(float(heading-90.),Usd.TimeCode(t)):
            raise RuntimeError('Could not orient a pedestrian.')
        if t%2==0:
            tc=Usd.TimeCode(1.+phase)
            if not atr.Set(clip.GetTranslationsAttr().Get(tc),Usd.TimeCode(t)) or not ar.Set(clip.GetRotationsAttr().Get(tc),Usd.TimeCode(t)) or not asc.Set(clip.GetScalesAttr().Get(tc),Usd.TimeCode(t)):
                raise RuntimeError('Could not animate a pedestrian.')

def apply(stage,plan):
    if plan['stage']!=stage or stage.GetPrimAtPath(GROUP).GetAttribute(MARKER):
        raise RuntimeError('The scene changed after preflight.')
    root=plan['root']
    try:
        for i,(route,sex) in enumerate(zip(plan['routes'],SPEC)):
            if i<3:
                person,attrs,actor,anim=plan['people'][i]
                if i==2:
                    # Keep the original asset for reversibility; replace its
                    # visible appearance with the distinct uniformed model.
                    UsdGeom.Imageable(actor).MakeInvisible()
                    actor=_make_actor(stage,person.GetPath().AppendChild('Character_Variant'),sex)
            else:
                path=GROUP.AppendChild(NEW[i-3]); person=UsdGeom.Xform.Define(stage,path)
                attrs=[person.AddTranslateOp().GetAttr(),person.AddRotateYOp().GetAttr()]
                actor=_make_actor(stage,path.AppendChild('Character'),sex)
                anim=UsdSkel.Animation.Define(stage,path.AppendChild('WalkAnimation'))
            source,clip,joints,ground=plan['clips'][sex]
            if not anim.CreateJointsAttr().Set(joints): raise RuntimeError('Could not set pedestrian joints.')
            _bind_actor(stage,actor,anim,joints)
            if i==4: plan['wardrobe'].apply(stage,actor)
            _write_motion(route,attrs,anim,clip,ground)
        if not stage.GetPrimAtPath(GROUP).CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not mark the pedestrian update.')
        if stage.GetEndTimeCode()!=plan['end']: raise RuntimeError('Timeline changed unexpectedly.')
    except Exception as error:
        if not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
            raise RuntimeError('Scene restore failed. Do not save.') from error
        raise RuntimeError('No changes kept; original scene restored. '+str(error)) from error
    print('Five continuous walking routes are ready. Check feet, turns, and clothing in Composer; scene not saved.')

def run_in_composer():
    import omni.usd,omni.timeline
    timeline=omni.timeline.get_timeline_interface()
    if timeline.is_playing(): raise RuntimeError('Pause playback before updating the pedestrians.')
    stage=omni.usd.get_context().get_stage()
    plan=preflight(stage);apply(stage,plan)

if __name__=='__main__': run_in_composer()
