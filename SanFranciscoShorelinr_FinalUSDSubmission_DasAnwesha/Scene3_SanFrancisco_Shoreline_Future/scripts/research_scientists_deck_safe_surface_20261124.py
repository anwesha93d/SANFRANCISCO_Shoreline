"""Add a moving research deck and two posed researchers to the open stage.

The platform follows the existing overlook's vertical animation. Characters
reuse locally available textured ActorCore models, with held natural poses;
the study activity is staged, not autonomous. The stage is not saved.
"""
from pathlib import Path
import importlib.util,math,os
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

GROUP=Sdf.Path('/Research_Water_Level_Deck_20261124')
DECK=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')
SURFACE=DECK.AppendChild('Cube_001')
WATER=Sdf.Path('/World/Water')
PACKAGE=Path(__file__).resolve().parent/'research_scientist_assets'
ASSETS={
 'male':PACKAGE/'male/party-m-0001.usd',
 'female':PACKAGE/'female/business-f-0002.usd'}
FRAMES=(0,160,320,480,640,800,960,1120,1240)

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('research_scene_guard',str(path))
    if not spec or not spec.loader:raise RuntimeError('Missing waterfront safety helper: '+str(path))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def _bounds(stage,path,t):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Missing stage object: '+str(path))
    box=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
    if box.IsEmpty():raise RuntimeError('Cannot measure stage object: '+str(path))
    return box

def _component_bounds(stage,path,t):
    """Measure visible geometric components separately, avoiding broad unions.

    A distant loaded fixture must not make the enclosing walkway's bounding
    rectangle overlap the proposed deck. Genuine individual mesh overlaps are
    still rejected, including new fixtures and accessories on the walkway.
    """
    prim=stage.GetPrimAtPath(path)
    if not prim:raise RuntimeError('Missing stage object: '+str(path))
    cache=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False)
    components=[]
    for part in Usd.PrimRange(prim):
        if not part.IsA(UsdGeom.Gprim):continue
        imageable=UsdGeom.Imageable(part)
        if imageable and imageable.ComputeVisibility(Usd.TimeCode(t))==UsdGeom.Tokens.invisible:continue
        box=cache.ComputeWorldBound(part).ComputeAlignedRange()
        if not box.IsEmpty():components.append(box)
    # Preserve a conservative check for supported aggregate/instanced objects.
    if not components:
        box=cache.ComputeWorldBound(prim).ComputeAlignedRange()
        if not box.IsEmpty():components.append(box)
    if not components:raise RuntimeError('Cannot measure stage object: '+str(path))
    return components

def _pose(sex):
    import json
    posefile=PACKAGE/(sex+'_pose.json')
    if not ASSETS[sex].is_file() or not posefile.is_file():raise RuntimeError('Researcher character or pose is missing: '+sex)
    src=Usd.Stage.Open(str(ASSETS[sex]))
    if not src:raise RuntimeError('Could not open researcher character: '+sex)
    skels=[p for p in src.Traverse() if p.IsA(UsdSkel.Skeleton)]
    if len(skels)!=1:raise RuntimeError('Unexpected researcher skeleton: '+sex)
    data=json.loads(posefile.read_text(encoding='utf-8'));joints=Vt.TokenArray(data.get('joints',[]))
    if not joints or joints!=UsdSkel.Skeleton(skels[0]).GetJointsAttr().Get():raise RuntimeError('Researcher pose does not match the character: '+sex)
    t,r,s=data.get('translations',[]),data.get('rotations',[]),data.get('scales',[])
    if any(len(v)!=len(joints) for v in (t,r,s)) or not math.isfinite(float(data.get('ground',float('nan')))):raise RuntimeError('Incomplete researcher pose: '+sex)
    return {'joints':joints,'translations':Vt.Vec3fArray([Gf.Vec3f(*v) for v in t]),
            'rotations':Vt.QuatfArray([Gf.Quatf(v[0],Gf.Vec3f(*v[1:])) for v in r]),
            'scales':Vt.Vec3hArray([Gf.Vec3h(*v) for v in s]),'ground':float(data['ground'])}

def _jacket_uv(v):
    x,y=float(v[0]),1-float(v[1])
    return ((.03<x<.53 and .68<y<.97) or (.57<x<.73 and .40<y<.98) or (.89<x<.985 and .37<y<.65))

def _male_jacket(mesh):
    geo=UsdGeom.Mesh(mesh);counts=geo.GetFaceVertexCountsAttr().Get();uv=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st0')
    if not uv or uv.GetInterpolation()!='faceVarying' or not uv.IsIndexed():raise RuntimeError('Male jacket texture mapping is missing.')
    values,indices=uv.Get(),uv.GetIndices()
    if len(counts)!=14490 or len(values)!=8520 or len(indices)!=43470:raise RuntimeError('Male jacket geometry has changed.')
    selected=[];offset=0
    for face,n in enumerate(counts):
        if all(_jacket_uv(values[indices[offset+j]]) for j in range(n)):selected.append(face)
        offset+=n
    if len(selected)!=2960:raise RuntimeError('Male jacket selection differs from checked mapping.')
    return selected

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter waterfront timeline.')
    if stage.GetPrimAtPath(GROUP):raise RuntimeError('The research deck is already present.')
    src=stage.GetPrimAtPath(DECK);water=stage.GetPrimAtPath(WATER)
    if not src or not water:raise RuntimeError('The overlook deck or water is missing.')
    attr=src.GetAttribute('xformOp:translate')
    if not attr or attr.GetTimeSamples()!=list(map(float,FRAMES)):raise RuntimeError('The overlook deck animation differs from expected.')
    surface=stage.GetPrimAtPath(SURFACE)
    if not surface or not surface.IsA(UsdGeom.Mesh):raise RuntimeError('The overlook walking surface is missing; no changes made.')
    water_motion=water.GetAttribute('xformOp:translate')
    if not water_motion:raise RuntimeError('The water motion is unavailable; no changes made.')
    water_base=water_motion.Get(Usd.TimeCode(0))
    if water_base is None:raise RuntimeError('The initial water level is unavailable; no changes made.')
    floor0=_bounds(stage,SURFACE,0);lo,hi=floor0.GetMin(),floor0.GetMax()
    if hi[0]-lo[0]<400 or hi[2]-lo[2]<800 or hi[1]-lo[1]>100:
        raise RuntimeError('The overlook walking surface geometry is unexpected; no changes made.')
    # The landing is authored at X=300..600, Z=1817..1943. It must meet
    # this actual deck surface, independently of lamps, railings or people.
    if abs(hi[0]-300.)>20 or lo[2]>1817 or hi[2]<1943:
        raise RuntimeError('The overlook moved away from the proposed landing; no changes made.')
    water_box=_bounds(stage,WATER,0)
    if not (25. < hi[1]-water_box.GetMax()[1] < 500.):
        raise RuntimeError('The overlook is not at a safe height above the water; no changes made.')
    values=[]
    for t in FRAMES:
        value=attr.Get(Usd.TimeCode(t));b=_bounds(stage,SURFACE,t)
        water_value=water_motion.Get(Usd.TimeCode(t))
        if value is None or water_value is None:raise RuntimeError('The overlook or water motion is unavailable.')
        values.append(float(b.GetMax()[1]))
        if abs((values[-1]-values[0])-(water_value[1]-water_base[1]))>2.:
            raise RuntimeError('The overlook no longer follows the expected rising-water motion; no changes made.')
    wb=_bounds(stage,WATER,0)
    if not (wb.GetMin()[0]<600 and wb.GetMax()[0]>1100 and wb.GetMin()[2]<1570 and wb.GetMax()[2]>2070):raise RuntimeError('The proposed research deck is outside the water surface.')
    # Broad clearance for floating platform and people; the landing intentionally
    # meets the overlook edge. Ignore the water surface itself.
    blockers=['/World/Waterfront_Reference_Models/FIXED_curved_promenade','/World/Waterfront_Reference_Models/SEPARATE_connection_deck','/SeaLevelDisplay_Installed','/SeaLevelBuoy_PhysX_Baked','/Guided_Floating_Flood_Barrier_20261123']
    for i in range(1,6):blockers.append('/Waterfront_Pedestrian_Preview/Person_%02d_%s'%(i,'male' if i in (1,3) else 'female'))
    for t,top in zip(FRAMES,values):
        lo=Gf.Vec3d(600,top-50,1570);hi=Gf.Vec3d(1100,top+235,2070)
        for name in blockers:
            obj=stage.GetPrimAtPath(name)
            if not obj:continue
            for b in _component_bounds(stage,name,t):
                if all(lo[k]<b.GetMax()[k]+20 and b.GetMin()[k]-20<hi[k] for k in range(3)):
                    raise RuntimeError('The research deck could overlap '+name+' at frame '+str(t)+'.')
    poses={sex:_pose(sex) for sex in ASSETS};helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'heights':values,'poses':poses,'helper':helper,'snapshot':helper._snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore previous scene; do not save.')

def _material(stage,scope,name,color,emission=(0,0,0)):
    mat=UsdShade.Material.Define(stage,scope.AppendChild(name));shader=UsdShade.Shader.Define(stage,scope.AppendPath(name+'/Surface'))
    shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.72)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');return mat

def _cube(stage,path,position,size,mat):
    obj=UsdGeom.Cube.Define(stage,path);obj.CreateSizeAttr(1.);obj.AddTranslateOp().Set(Gf.Vec3d(*position));obj.AddScaleOp().Set(Gf.Vec3f(*size))
    if not UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(mat):raise RuntimeError('Could not bind research platform material.')
    return obj

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(GROUP):raise RuntimeError('The scene changed after research deck preflight.')
    try:
        group=UsdGeom.Xform.Define(stage,GROUP);move=group.AddTranslateOp()
        for t,y in zip(FRAMES,plan['heights']):
            if not move.Set(Gf.Vec3d(850,y,1820),Usd.TimeCode(t)):raise RuntimeError('Cannot sync research deck to overlook.')
        group.GetPrim().SetCustomDataByKey('description','Research field deck: two posed researchers reviewing a map and instruments. The deck follows the existing overlook; people are staged, not autonomous.')
        looks=GROUP.AppendChild('Looks');UsdGeom.Scope.Define(stage,looks)
        deckmat=_material(stage,looks,'Paving',(.53,.56,.55));edge=_material(stage,looks,'Frame',(.19,.22,.23));rail=_material(stage,looks,'Railing',(.55,.60,.60));desk=_material(stage,looks,'Worktable',(.23,.27,.28));paper=_material(stage,looks,'ResearchMap',(.79,.82,.78));display=_material(stage,looks,'DataDisplay',(.03,.20,.23),(.02,.13,.16));accent=_material(stage,looks,'DataInk',(.08,.45,.47),(.02,.06,.06))
        geom=GROUP.AppendChild('Deck');UsdGeom.Xform.Define(stage,geom)
        _cube(stage,geom.AppendChild('Platform'),(0,-10,0),(500,20,500),deckmat)
        _cube(stage,geom.AppendChild('RimFront'),(246,-12,0),(8,24,500),edge)
        _cube(stage,geom.AppendChild('RimBack'),(-246,-12,0),(8,24,500),edge)
        # Low pontoons move with the deck, avoiding tall detached support piles.
        for i,z in enumerate((-180,180)):_cube(stage,geom.AppendChild('Float_%d'%i),(0,-49,z),(430,58,72),edge)
        # Narrow landing reaches the animated overlook; omitted rail at this entry.
        _cube(stage,geom.AppendChild('Landing'),(-400,-8,60),(300,16,125),deckmat)
        for side in (-1,1):
            z=side*246
            _cube(stage,geom.AppendChild('SideRail_%s'%('L' if side<0 else 'R')),(0,105,z),(500,6,6),rail)
            for i,x in enumerate((-240,0,240)):_cube(stage,geom.AppendChild('SidePost_%s_%d'%('L' if side<0 else 'R',i)),(x,52,z),(7,104,7),rail)
        _cube(stage,geom.AppendChild('OuterRail'),(246,105,0),(6,6,500),rail)
        for i,z in enumerate((-240,0,240)):_cube(stage,geom.AppendChild('OuterPost_%d'%i),(246,52,z),(7,104,7),rail)
        # A map and instrumentation make the static people read as researchers.
        work=GROUP.AppendChild('ResearchStation');UsdGeom.Xform.Define(stage,work)
        _cube(stage,work.AppendChild('TableTop'),(5,82,120),(120,8,180),desk)
        for i,(x,z) in enumerate(((-45,45),(-45,195),(55,45),(55,195))):_cube(stage,work.AppendChild('TableLeg_%d'%i),(x,39,z),(6,78,6),rail)
        _cube(stage,work.AppendChild('Map'),(0,87,135),(76,2,90),paper)
        for i in range(4):_cube(stage,work.AppendChild('MapLine_%d'%i),(2,88,103+i*14),(58,1.5,2),accent)
        _cube(stage,work.AppendChild('ScreenStand'),(10,105,65),(8,40,8),rail)
        _cube(stage,work.AppendChild('InstrumentScreen'),(10,134,65),(8,54,70),display)
        for i,h in enumerate((10,15,22,33,39)):_cube(stage,work.AppendChild('Graph_%d'%i),(15,111+h/2,40+i*10),(2,h,4),accent)
        for sex,position in (('male',(-155,-plan['poses']['male']['ground'],70)),('female',(-155,-plan['poses']['female']['ground'],200))):
            path=GROUP.AppendChild('Researcher_'+sex.title());person=UsdGeom.Xform.Define(stage,path)
            person.AddTranslateOp().Set(Gf.Vec3d(*position));person.AddRotateYOp().Set(0.)
            actor=UsdGeom.Xform.Define(stage,path.AppendChild('Character'))
            rootpath=plan['root'].realPath
            ref=os.path.relpath(str(ASSETS[sex]),os.path.dirname(rootpath)).replace('\\','/') if rootpath else str(ASSETS[sex]).replace('\\','/')
            if not ref.startswith('.') and not os.path.isabs(ref):ref='./'+ref
            if not actor.GetPrim().GetReferences().AddReference(ref):raise RuntimeError('Cannot load researcher character: '+sex)
            skeletons=[p for p in Usd.PrimRange(actor.GetPrim()) if p.IsA(UsdSkel.Skeleton)]
            if len(skeletons)!=1:raise RuntimeError('Unexpected researcher rig: '+sex)
            pose=plan['poses'][sex];anim=UsdSkel.Animation.Define(stage,path.AppendChild('StandingPose'))
            anim.CreateJointsAttr().Set(pose['joints']);anim.CreateTranslationsAttr().Set(pose['translations']);anim.CreateRotationsAttr().Set(pose['rotations']);anim.CreateScalesAttr().Set(pose['scales'])
            if not UsdSkel.BindingAPI.Apply(skeletons[0]).CreateAnimationSourceRel().SetTargets([anim.GetPath()]):raise RuntimeError('Cannot set researcher pose: '+sex)
            if sex=='male':
                meshes=[p for p in Usd.PrimRange(actor.GetPrim()) if p.IsA(UsdGeom.Mesh)]
                if len(meshes)!=1:raise RuntimeError('Unexpected researcher clothing mesh.')
                mesh=meshes[0];faces=_male_jacket(mesh);original=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
                if not original:raise RuntimeError('Researcher clothing material is unavailable.')
                mat=UsdShade.Material.Define(stage,path.AppendPath('Looks/ResearchJacket'))
                if not mat.GetPrim().GetReferences().AddInternalReference(original.GetPath()):raise RuntimeError('Cannot create researcher jacket material.')
                shader=stage.GetPrimAtPath(mat.GetPath().AppendChild('Shader'))
                if not shader or not shader.GetAttribute('inputs:diffuse_color_constant').Set(Gf.Vec3f(.72,.73,.70)) or not shader.GetAttribute('inputs:diffuse_texture_strength').Set(.18):raise RuntimeError('Cannot set researcher jacket color.')
                subset=UsdShade.MaterialBindingAPI(mesh).CreateMaterialBindSubset('ResearchJacket',Vt.IntArray(faces))
                if not subset or not UsdShade.MaterialBindingAPI.Apply(subset.GetPrim()).Bind(mat):raise RuntimeError('Cannot bind researcher jacket.')
        if plan['helper']._snapshot(stage)!=plan['snapshot']:raise RuntimeError('Existing scene animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    print('Added a moving research platform with two posed researchers and a field analysis station. Scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
