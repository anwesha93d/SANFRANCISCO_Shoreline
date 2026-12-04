"""Replace the two new uniformed women with clothed casual walking figures.

Run in the open Composer scene, paused. Original workers remain hidden under
their previous prims. The walking paths, water, and timeline are retained.
"""
import json, math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdSkel, Vt

ROOT=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
GROUP=Sdf.Path('/Waterfront_Pedestrian_Preview')
ASSET=ROOT/'people_assets/nvidia_characters/Assets/Characters/Reallusion/ActorCore/Business_F_0002/business-f-0002.usd'
CLIP=ROOT/'female_distinct_walk.usdc'
NEW_GROUND=ROOT/'people_assets/ground_female_distinct.json'
OLD_GROUND=ROOT/'people_assets/ground_uniform_female.json'
MASK=ROOT/'people_assets/casual_jacket_face_indices.json'
MARKER='userProperties:casualWomen20261122'
NAMES=('Person_04_female','Person_05_female')
COLORS=((.62,.12,.15),(.08,.37,.34))

def _load_clip():
    source=Usd.Stage.Open(str(CLIP))
    anims=[p for p in source.Traverse() if p.IsA(UsdSkel.Animation)] if source else []
    if len(anims)!=1: raise RuntimeError('Casual walking clip is missing or ambiguous.')
    a=UsdSkel.Animation(anims[0]); j=a.GetJointsAttr().Get()
    source_asset=Usd.Stage.Open(str(ASSET));skels=[p for p in source_asset.Traverse() if p.IsA(UsdSkel.Skeleton)] if source_asset else []
    if len(skels)!=1 or skels[0].GetAttribute('joints').Get()!=j:
        raise RuntimeError('Casual model and walking animation do not match.')
    def load(path):
        v=json.loads(path.read_text(encoding='utf-8'))
        if len(v)!=32 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in v):
            raise RuntimeError('Foot calibration is invalid: '+str(path))
        return v
    return source,a,j,load(NEW_GROUND),load(OLD_GROUND)

def _interp(values,phase):
    i=int(phase);u=phase-i
    return values[i]*(1-u)+values[i+1]*u

def _phases(positions):
    dist=[0.]
    for a,b in zip(positions,positions[1:]):
        dist.append(dist[-1]+math.hypot(a[0]-b[0],a[2]-b[2]))
    if dist[-1]<200: raise RuntimeError('Unexpected walking route.')
    cycles=max(1,round(dist[-1]/155.))
    return [(d/dist[-1]*31.*cycles)%31. for d in dist]

def _materials(stage,actor,color,face_ids):
    meshes=[p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh)]
    if len(meshes)!=1: raise RuntimeError('Casual model has unexpected mesh layout.')
    mesh=meshes[0]; counts=UsdGeom.Mesh(mesh).GetFaceVertexCountsAttr().Get()
    if len(counts)!=19658 or not face_ids or min(face_ids)<0 or max(face_ids)>=len(counts):
        raise RuntimeError('Casual clothing face mapping differs from the checked model.')
    original=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
    if not original: raise RuntimeError('Casual model material is unavailable.')
    scope=actor.GetPath().AppendChild('CasualWardrobe'); UsdGeom.Scope.Define(stage,scope)
    mat=UsdShade.Material.Define(stage,scope.AppendChild('Jacket'))
    if not mat.GetPrim().GetReferences().AddInternalReference(original.GetPath()):
        raise RuntimeError('Could not copy the original clothing material.')
    shader=stage.GetPrimAtPath(mat.GetPath().AppendChild('Shader'))
    color_attr=shader.GetAttribute('inputs:diffuse_color_constant') if shader else None
    strength=shader.GetAttribute('inputs:diffuse_texture_strength') if shader else None
    if not color_attr or not strength or not color_attr.Set(Gf.Vec3f(*color)) or not strength.Set(.18):
        raise RuntimeError('Could not color the casual jacket.')
    subset=UsdShade.MaterialBindingAPI(mesh).CreateMaterialBindSubset('CasualJacket',Vt.IntArray(face_ids))
    if not subset or not UsdShade.MaterialBindingAPI.Apply(subset.GetPrim()).Bind(mat):
        raise RuntimeError('Could not apply the jacket-only material.')
    actual=UsdShade.MaterialBindingAPI(subset.GetPrim()).ComputeBoundMaterial()[0]
    if not actual or actual.GetPath()!=mat.GetPath(): raise RuntimeError('Jacket material was overridden.')
    return mesh,subset

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:
        raise RuntimeError('Select the editable root layer.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront animation.')
    group=stage.GetPrimAtPath(GROUP)
    if not group or not group.GetAttribute('userProperties:continuousFiveWalkers20261122'):
        raise RuntimeError('Expected the five-walker update first.')
    if group.GetAttribute(MARKER): raise RuntimeError('The casual wardrobe update is already installed.')
    if not ASSET.is_file() or not CLIP.is_file() or not MASK.is_file():
        raise RuntimeError('Casual model or wardrobe files are missing.')
    source,clip,joints,newg,oldg=_load_clip()
    face_ids=json.loads(MASK.read_text(encoding='utf-8'))
    if len(face_ids)!=3999 or len(set(face_ids))!=len(face_ids): raise RuntimeError('Casual clothing mask is invalid.')
    people=[]
    for name in NAMES:
        path=GROUP.AppendChild(name);p=stage.GetPrimAtPath(path)
        old=stage.GetPrimAtPath(path.AppendChild('Character'))
        anim=UsdSkel.Animation(stage.GetPrimAtPath(path.AppendChild('WalkAnimation')))
        if not p or not old or not anim or stage.GetPrimAtPath(path.AppendChild('CasualCharacter')):
            raise RuntimeError('Expected worker or animation is missing: '+str(path))
        refs=old.GetMetadata('references');refs=refs.GetAppliedItems() if refs else []
        if len(refs)!=1 or 'uniform_f_0001' not in refs[0].assetPath.lower():
            raise RuntimeError('The expected uniformed woman is different: '+str(path))
        tr=p.GetAttribute('xformOp:translate');yaw=p.GetAttribute('xformOp:rotateY')
        frames=list(map(float,range(1241))); af=list(map(float,range(0,1241,2)))
        if not tr or not yaw or tr.GetTimeSamples()!=frames or yaw.GetTimeSamples()!=frames:
            raise RuntimeError('The walking path has unexpected edits: '+str(path))
        for name2 in ('translations','rotations','scales'):
            a=anim.GetPrim().GetAttribute(name2)
            if not a or a.GetTimeSamples()!=af: raise RuntimeError('Walking animation differs: '+str(path))
        positions=[tr.Get(Usd.TimeCode(t)) for t in frames]
        if any(v is None for v in positions): raise RuntimeError('Cannot read walking positions.')
        people.append((p,old,anim,tr,positions,_phases(positions)))
    return {'stage':stage,'root':root,'before':root.ExportToString(),'clip':clip,'clip_stage':source,
            'joints':joints,'new_ground':newg,'old_ground':oldg,'faces':face_ids,'people':people}

def apply(stage,plan):
    if plan['stage']!=stage or stage.GetPrimAtPath(GROUP).GetAttribute(MARKER):
        raise RuntimeError('Scene changed after the check.')
    root=plan['root']
    try:
        for i,(person,old,anim,tr,positions,phases) in enumerate(plan['people']):
            UsdGeom.Imageable(old).MakeInvisible()
            actor=UsdGeom.Xform.Define(stage,person.GetPath().AppendChild('CasualCharacter')).GetPrim()
            if not actor.GetReferences().AddReference(str(ASSET).replace('\\','/')):
                raise RuntimeError('Cannot add casual character.')
            skeletons=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
            if len(skeletons)!=1 or skeletons[0].GetAttribute('joints').Get()!=plan['joints']:
                raise RuntimeError('Casual skeleton does not match its gait.')
            if not anim.CreateJointsAttr().Set(plan['joints']): raise RuntimeError('Cannot set walking joints.')
            if not UsdSkel.BindingAPI.Apply(skeletons[0]).CreateAnimationSourceRel().SetTargets([anim.GetPath()]):
                raise RuntimeError('Cannot bind the casual walk.')
            _materials(stage,actor,COLORS[i],plan['faces'])
            src=plan['clip'];atr=anim.CreateTranslationsAttr();ar=anim.CreateRotationsAttr();asc=anim.CreateScalesAttr()
            for t,(pos,phase) in enumerate(zip(positions,phases)):
                y=pos[1]+_interp(plan['old_ground'],phase)-_interp(plan['new_ground'],phase)
                if not tr.Set(Gf.Vec3d(pos[0],y,pos[2]),Usd.TimeCode(t)): raise RuntimeError('Cannot adjust foot height.')
                if t%2==0:
                    tc=Usd.TimeCode(1.+phase)
                    if not atr.Set(src.GetTranslationsAttr().Get(tc),Usd.TimeCode(t)) or not ar.Set(src.GetRotationsAttr().Get(tc),Usd.TimeCode(t)) or not asc.Set(src.GetScalesAttr().Get(tc),Usd.TimeCode(t)):
                        raise RuntimeError('Cannot update the casual walk.')
            if UsdGeom.Imageable(old).ComputeVisibility(Usd.TimeCode(0))!=UsdGeom.Tokens.invisible:
                raise RuntimeError('The worker is still visible.')
            for t in (0,320,620,1120,1240):
                p=tr.Get(Usd.TimeCode(t));q=positions[t]
                if abs(p[0]-q[0])>1e-5 or abs(p[2]-q[2])>1e-5:
                    raise RuntimeError('Walking route changed unexpectedly.')
        if not stage.GetPrimAtPath(GROUP).CreateAttribute(MARKER,Sdf.ValueTypeNames.Bool,custom=True).Set(True):
            raise RuntimeError('Could not mark the casual update.')
    except Exception as error:
        if not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
            raise RuntimeError('Restoration failed. Do not save the scene.') from error
        raise RuntimeError('No changes kept; the scene was restored. '+str(error)) from error
    print('Two uniformed women now have casual outfits with different jackets. Walking routes preserved.')
    print('Preview clothing, walking and hands in Composer. This script did not save the scene.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
