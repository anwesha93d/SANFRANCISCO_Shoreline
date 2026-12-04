"""Add four rigged, distinct casual walkers to the present waterfront.

Run in the Omniverse Script Editor with the present USD open and playback
paused. Uses the existing project's checked ActorCore people, wardrobe
variants, and retargeted walking clips. Routes are authored, not autonomous.
"""
from pathlib import Path
import json, math, shutil
from pxr import Usd,UsdGeom,UsdSkel,Sdf,Gf

GROUP='/Present_Casual_Pedestrians_2026'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
FUTURE_REL=Path('Scene3_SanFrancisco_Shoreline_Future')/'SanFrancisco_Waterfront_Partial_Working_20261126.usd'
PEOPLE=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
PACK=PEOPLE/'people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore'
SPECS=[('Person_01_male','male','Character','Party_M_0001','party-m-0001.usd'),
       ('Person_04_female','female','CasualCharacter','Business_F_0002','business-f-0002.usd'),
       ('Person_03_male','male','Character','Party_M_0001','party-m-0001.usd'),
       ('Person_05_female','female','CasualCharacter','Business_F_0002','business-f-0002.usd')]
CLIPS={'male':(PEOPLE/'routes_retarget_export.usdc',PEOPLE/'people_assets/ground_male.json'),
       'female':(PEOPLE/'female_distinct_walk.usdc',PEOPLE/'people_assets/ground_female_distinct.json')}

def surface_index(stage, sidewalk):
    meshes=[p for p in Usd.PrimRange(sidewalk) if p.IsA(UsdGeom.Mesh)]
    if len(meshes)!=1:raise RuntimeError('The sidewalk mesh is missing or ambiguous.')
    prim=meshes[0];mesh=UsdGeom.Mesh(prim);points=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();ids=mesh.GetFaceVertexIndicesAttr().Get()
    if not points or not counts or not ids:raise RuntimeError('The sidewalk geometry is incomplete.')
    matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(prim)
    vertices=[matrix.Transform(p) for p in points];bins={};offset=0
    for count in counts:
        face=ids[offset:offset+count];offset+=count
        if count<3:continue
        a=vertices[face[0]]
        for j in range(1,count-1):
            b=vertices[face[j]];c=vertices[face[j+1]]
            den=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(den)<1e-8:continue
            tri=(a,b,c,den);lo=math.floor(min(a[0],b[0],c[0])/150);hi=math.floor(max(a[0],b[0],c[0])/150)
            if hi-lo>100:raise RuntimeError('Unexpected sidewalk triangle size.')
            for k in range(lo,hi+1):bins.setdefault(k,[]).append(tri)
    def height(x,z):
        hits=[]
        for a,b,c,den in bins.get(math.floor(x/150),[]):
            u=((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/den
            v=((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/den
            if u>=-1e-5 and v>=-1e-5 and u+v<=1.00001:hits.append(u*a[1]+v*b[1]+(1-u-v)*c[1])
        if not hits:raise RuntimeError('A walking route leaves the visible sidewalk; no people added.')
        return max(hits)
    return height

def stadium(u,lo,hi,z,r):
    length=hi-lo;distance=(u%1.0)*(2*length+2*math.pi*r)
    if distance<length:return lo+distance,z-r
    if distance<length+math.pi*r:
        a=math.pi-(distance-length)/r;return hi+r*math.sin(a),z+r*math.cos(a)
    if distance<2*length+math.pi*r:return hi-(distance-length-math.pi*r),z+r
    a=-(distance-2*length-math.pi*r)/r;return lo+r*math.sin(a),z+r*math.cos(a)

def load_clip(sex):
    clip_path,ground_path=CLIPS[sex]
    if not clip_path.is_file() or not ground_path.is_file():raise RuntimeError('Missing checked walk or foot data for '+sex)
    source=Usd.Stage.Open(str(clip_path),load=Usd.Stage.LoadAll)
    anims=[p for p in source.Traverse() if p.IsA(UsdSkel.Animation)] if source else []
    if len(anims)!=1:raise RuntimeError('Walking clip is unavailable for '+sex)
    anim=UsdSkel.Animation(anims[0]);joints=anim.GetJointsAttr().Get();ground=json.loads(ground_path.read_text(encoding='utf8'))
    if not joints or len(joints)<70 or len(ground)!=32 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in ground):raise RuntimeError('Walking rig or foot calibration is incomplete for '+sex)
    for t in (1,8,16,24,32):
        for attr in (anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()):
            if attr.Get(Usd.TimeCode(t)) is None:raise RuntimeError('Incomplete walking animation for '+sex)
    return source,anim,joints,ground

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up centimetre scene.')
    if stage.GetPrimAtPath(GROUP):raise RuntimeError('Present pedestrians have already been added.')
    sidewalk=stage.GetPrimAtPath(SIDEWALK)
    if not sidewalk:raise RuntimeError('The manually placed sidewalk was not found.')
    stage.Load(sidewalk.GetPath())
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(sidewalk).ComputeAlignedBox()
    if bbox.IsEmpty():raise RuntimeError('The sidewalk did not load.')
    mn,mx=bbox.GetMin(),bbox.GetMax();width=mx[2]-mn[2];length=mx[0]-mn[0]
    if length<3000 or width<400:raise RuntimeError('The sidewalk dimensions differ from the expected scene.')
    start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode();fps=stage.GetTimeCodesPerSecond()
    if end-start<300 or fps<=0:raise RuntimeError('The scene timeline is too short for the walking cycle.')
    future_path=Path(layer.realPath).parent.parent/FUTURE_REL
    if not future_path.is_file():raise RuntimeError('The future scene containing the checked people was not found.')
    future=Usd.Stage.Open(str(future_path),load=Usd.Stage.LoadNone)
    if not future:raise RuntimeError('Could not open the future scene.')
    for name,sex,actor,folder,file in SPECS:
        if not future.GetRootLayer().GetPrimAtPath('/Waterfront_Pedestrian_Preview/'+name):raise RuntimeError('Missing future character: '+name)
        if not (PACK/folder/file).is_file():raise RuntimeError('Missing existing human asset: '+folder)
    clips={sex:load_clip(sex) for sex in ('male','female')}
    get_height=surface_index(stage,sidewalk)
    radius=min(65.0,width*.12);route_length=400.0;period=2*route_length+2*math.pi*radius
    safe_min=mn[0]+350;safe_max=mx[0]-350
    if (safe_max-safe_min)/4<route_length+2*radius+100:raise RuntimeError('The sidewalk is too short for four separated walking routes.')
    center_z=(mn[2]+mx[2])/2
    # Check the real, uneven sidewalk at route positions before changing USD.
    plans=[]
    for i,spec in enumerate(SPECS):
        cx=safe_min+(i+.5)*(safe_max-safe_min)/4;lo=cx-route_length/2;hi=cx+route_length/2
        cz=center_z+(i%2-.5)*min(100.0,width*.15);offset=.5 if i%2 else 0.0
        raw=[];headings=[];last=0
        sample_count=int(math.ceil((end-start)/2.0))
        times=[start+2*j for j in range(sample_count+1)];times[-1]=end
        for t in times:
            u=(t-start)/(end-start)+offset;x,z=stadium(u,lo,hi,cz,radius);xx,zz=stadium(u+0.00001,lo,hi,cz,radius)
            heading=math.degrees(math.atan2(xx-x,zz-z))-90
            if headings:heading=last+(heading-last+180)%360-180
            headings.append(heading);last=heading
            raw.append((x,z))
        surface_keys={j:get_height(*raw[j]) for j in range(0,len(raw),5)}
        surface_keys[len(raw)-1]=get_height(*raw[-1])
        ys=[];keys=sorted(surface_keys)
        for j in range(len(raw)):
            left=(j//5)*5;right=min(left+5,len(raw)-1)
            if left not in surface_keys:left=max(k for k in keys if k<=j)
            frac=0 if right==left else (j-left)/(right-left)
            ys.append(surface_keys[left]*(1-frac)+surface_keys[right]*frac)
        plans.append((times,raw,headings,ys,period))
    dest=Path(layer.realPath).parent/'assets'/'Present_Pedestrians'
    if not dest.parent.is_dir():raise RuntimeError('The present assets folder is missing.')
    # Copy character packages without overwriting existing differing assets.
    for folder in ('Party_M_0001','Business_F_0002'):
        src=PACK/folder;target=dest/folder
        if target.exists():
            for p in src.rglob('*'):
                if p.is_file() and (not (target/p.relative_to(src)).is_file() or (target/p.relative_to(src)).read_bytes()!=p.read_bytes()):raise RuntimeError('A different pedestrian asset already exists: '+str(target))
        else:shutil.copytree(src,target)
    licence=PEOPLE/'people_assets/nvidia_characters/PACKAGE-LICENSES/Characters_NVD-license.txt'
    if licence.is_file():
        target=dest/licence.name
        if target.exists() and target.read_bytes()!=licence.read_bytes():raise RuntimeError('An existing character licence differs.')
        if not target.exists():shutil.copy2(licence,target)
    before=layer.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,GROUP)
        for i,(spec,plan) in enumerate(zip(SPECS,plans)):
            name,sex,actor_name,folder,file=spec;times,positions,headings,ys,dist=plan
            old='/Waterfront_Pedestrian_Preview/'+name;new=GROUP+'/Walker_%02d_%s'%(i+1,sex)
            if not Sdf.CopySpec(future.GetRootLayer(),Sdf.Path(old),layer,Sdf.Path(new)):raise RuntimeError('Could not copy '+name)
            person=stage.GetPrimAtPath(new)
            for hidden in ('Character_Variant',) if sex=='male' else ('Character',):
                path=new+'/'+hidden
                if stage.GetPrimAtPath(path):stage.RemovePrim(path)
            actor=stage.GetPrimAtPath(new+'/'+actor_name)
            if not actor:raise RuntimeError('Character model did not copy: '+name)
            refs=actor.GetReferences();refs.ClearReferences();refs.AddReference('./assets/Present_Pedestrians/'+folder+'/'+file)
            # Slightly vary height and build without changing facial or skin materials.
            size=(1.0,.96,1.06,1.03)[i]
            UsdGeom.Xformable(actor).AddScaleOp(opSuffix='presentVariation').Set(Gf.Vec3f(size,size,size))
            skels=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
            source,clip,joints,ground=clips[sex]
            if len(skels)!=1 or skels[0].GetAttribute('joints').Get()!=joints:raise RuntimeError('Walk clip does not match the character skeleton: '+name)
            anim=UsdSkel.Animation(stage.GetPrimAtPath(new+'/WalkAnimation'))
            if not anim:raise RuntimeError('Walking animation was not copied: '+name)
            UsdSkel.BindingAPI.Apply(skels[0]).CreateAnimationSourceRel().SetTargets([anim.GetPath()])
            move=person.GetAttribute('xformOp:translate');yaw=person.GetAttribute('xformOp:rotateY')
            attrs=[anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr()]
            for attr in [move,yaw]+attrs:
                for t in attr.GetTimeSamples():attr.ClearAtTime(t)
            anim.CreateJointsAttr().Set(joints);cycles=max(1,round(dist/155.0))
            for t,(x,z),heading,y in zip(times,positions,headings,ys):
                phase=(((t-start)/(end-start))*31.0*cycles)%31.0
                ix=int(phase);frac=phase-ix;offset=ground[ix]*(1-frac)+ground[ix+1]*frac
                move.Set(Gf.Vec3d(x,y-offset*size,z),Usd.TimeCode(t));yaw.Set(float(heading),Usd.TimeCode(t))
                tc=Usd.TimeCode(1+phase)
                for target,origin in zip(attrs,(clip.GetTranslationsAttr(),clip.GetRotationsAttr(),clip.GetScalesAttr())):target.Set(origin.Get(tc),Usd.TimeCode(t))
            move.Set(Gf.Vec3d(positions[0][0],ys[0]-ground[0]*size,positions[0][1]));yaw.Set(float(headings[0]))
        print('Added four rigged casual pedestrians with continuous walking loops.')
        print('Character assets are in assets/Present_Pedestrians. Play and review before saving.')
    except Exception as e:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore scene after error; do not save.') from e
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first, then run the script.')
    run(omni.usd.get_context().get_stage())
