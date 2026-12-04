"""Install an illustrative, retargeted pedestrian preview in the open stage.

The original character assets and all existing scene animation are preserved.
This is authored animation, not collision-aware or autonomous navigation.
"""
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
import json, math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdSkel

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
GROUP=Sdf.Path('/Waterfront_Pedestrian_Preview')
ASSETS={
 'male':FOLDER/'people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Party_M_0001/party-m-0001.usd',
 'female':FOLDER/'people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Business_F_0002/business-f-0002.usd',
}
CLIPS={'male':FOLDER/'routes_retarget_export.usdc','female':FOLDER/'routes_retarget_female_export.usdc'}

def _clip(sex):
    source=Usd.Stage.Open(str(CLIPS[sex]))
    if not source: raise RuntimeError('Walk clip is unavailable for '+sex)
    animations=[p for p in source.Traverse() if p.IsA(UsdSkel.Animation)]
    if len(animations)!=1: raise RuntimeError('Walk clip has unexpected animations for '+sex)
    anim=UsdSkel.Animation(animations[0]);joints=anim.GetJointsAttr().Get()
    if not joints or len(joints)<70: raise RuntimeError('Walk clip skeleton is incomplete for '+sex)
    for attr in (anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()):
        for frame in (1,8,16,24,32):
            v=attr.Get(Usd.TimeCode(frame))
            if v is None or len(v)!=len(joints): raise RuntimeError('Walk clip data is incomplete for '+sex)
    path=FOLDER/'people_assets'/('ground_'+sex+'.json')
    with path.open(encoding='utf-8') as f: ground=json.load(f)
    if len(ground)!=32 or any(not isinstance(v,(float,int)) or not math.isfinite(v) for v in ground):
        raise RuntimeError('Foot calibration is invalid for '+sex)
    return source,anim,joints,ground

def _ground_at(ground,phase):
    i=int(phase);u=phase-i
    return ground[i]*(1-u)+ground[i+1]*u

def _segments(route):
    """Match gait to distance, ending each walking leg at a grounded stance."""
    positions=route['positions'];walking=route['walking'];count=len(positions)
    out=[0.]*count;phase=0.;start=0
    while start<count-1:
        if not walking[start]:
            out[start]=phase%31.;out[start+1]=phase%31.;start+=1;continue
        end=start
        while end<count-1 and walking[end]:end+=1
        distances=[math.hypot(positions[i+1][0]-positions[i][0],positions[i+1][2]-positions[i][2]) for i in range(start,end)]
        total=sum(distances)
        if total<1e-8: raise RuntimeError('Walking leg has no distance.')
        # Phases 0 and 15.5 both have the two feet close to the ground.
        # Adjust cadence modestly per leg to avoid stopping with a foot raised.
        half_steps=max(1,int(round(total/77.5)))
        travelled=0.;out[start]=phase%31.
        for j,d in enumerate(distances):
            travelled+=d;out[start+j+1]=(phase+15.5*half_steps*travelled/total)%31.
        phase+=15.5*half_steps;start=end
    return out

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer()!=root:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetPrimAtPath(GROUP): raise RuntimeError('The pedestrian preview already exists.')
    if stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the faster 0–1240 timeline at 60 fps.')
    for sex in ASSETS:
        if not ASSETS[sex].is_file() or not CLIPS[sex].is_file():
            raise RuntimeError('Missing original character or walk clip for '+sex)
    spec=spec_from_file_location('pedestrian_routes',str(FOLDER/'pedestrian_routes.py'))
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    routes=mod.routes(stage)
    if len(routes)!=3: raise RuntimeError('Expected three pedestrian routes.')
    clips={sex:_clip(sex) for sex in ASSETS}
    for sex,path in ASSETS.items():
        src=Usd.Stage.Open(str(path))
        skels=[p for p in src.Traverse() if p.IsA(UsdSkel.Skeleton)] if src else []
        if len(skels)!=1 or skels[0].GetAttribute('joints').Get()!=clips[sex][2]:
            raise RuntimeError('Character and walk joints differ for '+sex)
    return {'root':root,'before':root.ExportToString(),'routes':routes,'clips':clips,'end':stage.GetEndTimeCode()}

def apply(stage,plan):
    root=plan['root']
    if root!=stage.GetRootLayer() or stage.GetPrimAtPath(GROUP):
        raise RuntimeError('The stage changed after checking the preview.')
    try:
        UsdGeom.Xform.Define(stage,GROUP)
        for i,(route,sex) in enumerate(zip(plan['routes'],('male','female','male'))):
            path=GROUP.AppendChild('Person_%02d_%s'%(i+1,sex))
            parent=UsdGeom.Xform.Define(stage,path)
            move=parent.AddTranslateOp(); rotate=parent.AddRotateYOp()
            actor=UsdGeom.Xform.Define(stage,path.AppendChild('Character'))
            if not actor.GetPrim().GetReferences().AddReference(str(ASSETS[sex]).replace('\\','/')):
                raise RuntimeError('Could not reference '+sex+' character')
            skeletons=[p for p in Usd.PrimRange(actor.GetPrim()) if p.IsA(UsdSkel.Skeleton)]
            if len(skeletons)!=1: raise RuntimeError('Expected one character skeleton for '+sex)
            skel=skeletons[0];source,clip,joints,ground=plan['clips'][sex]
            if skel.GetAttribute('joints').Get()!=joints: raise RuntimeError('Walk does not match '+sex+' character')
            anim=UsdSkel.Animation.Define(stage,path.AppendChild('WalkAnimation'))
            anim.CreateJointsAttr().Set(joints)
            trans=anim.CreateTranslationsAttr();rots=anim.CreateRotationsAttr();scales=anim.CreateScalesAttr()
            binding=UsdSkel.BindingAPI.Apply(skel)
            if not binding.CreateAnimationSourceRel().SetTargets([anim.GetPath()]):
                raise RuntimeError('Could not attach walking animation')
            phases=_segments(route)
            for t,(pos,heading,phase) in enumerate(zip(route['positions'],route['headings_degrees'],phases)):
                if not move.Set(Gf.Vec3d(pos[0],pos[1]-_ground_at(ground,phase),pos[2]),Usd.TimeCode(t)):
                    raise RuntimeError('Could not place person at frame '+str(t))
                if not rotate.Set(float(heading-90.),Usd.TimeCode(t)):
                    raise RuntimeError('Could not orient person at frame '+str(t))
                # Sampling every second frame keeps the USD reasonably small;
                # linear/spherical interpolation supplies intermediate poses.
                transition=(t>0 and route['walking'][t-1]!=route['walking'][t])
                if t%2==0 or t==1240 or transition:
                    tc=Usd.TimeCode(1.+phase)
                    if not trans.Set(clip.GetTranslationsAttr().Get(tc),Usd.TimeCode(t)) or not rots.Set(clip.GetRotationsAttr().Get(tc),Usd.TimeCode(t)) or not scales.Set(clip.GetScalesAttr().Get(tc),Usd.TimeCode(t)):
                        raise RuntimeError('Could not author walking pose at frame '+str(t))
            targets=binding.GetAnimationSourceRel().GetTargets()
            if targets!=[anim.GetPath()] or stage.GetEndTimeCode()!=plan['end']:
                raise RuntimeError('Pedestrian preview validation failed.')
        print('Added three illustrative walking people. Playback routes follow the current animated surfaces.')
        print('Preview frame 0 and play. Character contact and obstacle avoidance are approximate. Scene not saved.')
    except Exception as error:
        if not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
            raise RuntimeError('Automatic restore failed; do not save the scene.') from error
        raise RuntimeError('No preview was kept; previous scene restored. '+str(error)) from error

def run_in_composer():
    import omni.usd,omni.timeline
    timeline=omni.timeline.get_timeline_interface()
    if timeline.is_playing():raise RuntimeError('Pause playback before adding people.')
    stage=omni.usd.get_context().get_stage();plan=preflight(stage);apply(stage,plan)

if __name__=='__main__':run_in_composer()
