"""Replace both screens with legible graphics and use a genuine standing clip.

The PNG screen set is generated from the existing 2026 CSV. Their visibility
uses the scene's existing month keys. The visitor walks in as before, then
transitions to the matching ActorCore standing motion already in assets.
"""
from pathlib import Path
import csv,json,math
from pxr import Usd,UsdGeom,UsdShade,UsdSkel,Sdf,Gf,Vt

ROOT='/World/Present_Water_Story_2026'
BOARD=ROOT+'/Floating_Display'
KIOSK=ROOT+'/Podium_And_Kiosk_2026/Pavement_Kiosk'
MARK=ROOT+'/Legible_Screens_And_Standing_2026'
PERSON='/Present_Casual_Pedestrians_2026/Walker_01_male'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
WALL='/World/Present_Digital_Glass_Wall'
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV')

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('The screen and standing-motion update is already present.')
    board=stage.GetPrimAtPath(BOARD);kiosk=stage.GetPrimAtPath(KIOSK);person=stage.GetPrimAtPath(PERSON);sidewalk=stage.GetPrimAtPath(SIDEWALK)
    actor=stage.GetPrimAtPath(PERSON+'/Character');anim=UsdSkel.Animation(stage.GetPrimAtPath(PERSON+'/WalkAnimation'))
    readings=[stage.GetPrimAtPath(WALL+'/Reading_%02d'%i) for i in range(11)]
    if not all([board,kiosk,person,sidewalk,actor,anim]+readings):raise RuntimeError('The existing displays, visitor or sidewalk were not found.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660:raise RuntimeError('Expected the existing 2026 timeline.')
    data=project/'data'/'San_Francisco_water_levels_2026_monthly.csv';folder=project/'assets'/'Water_Level_Screens_2026';metadata=folder/'screen_data.json'
    if not data.is_file() or not metadata.is_file():raise RuntimeError('The 2026 CSV or screen assets are missing.')
    with data.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    info=json.loads(metadata.read_text(encoding='utf-8-sig'))
    if len(rows)!=11 or info.get('months')!=list(MONTHS) or len(info.get('values_cm',[]))!=11:raise RuntimeError('The screen graphics do not match the expected monthly dataset.')
    for i,r in enumerate(rows):
        v=float(r['mean_water_level_m_relative_to_MSL']);stored=readings[i].GetAttribute('userProperties:meanLevelMetres').Get()
        if r.get('month')!='2026-%02d'%(i+1) or r.get('vertical_datum')!='MSL' or r.get('datum_epoch')!='1983-2001' or not math.isfinite(v) or stored is None or abs(v-stored)>1e-8 or abs(info['values_cm'][i]-v*100)>1e-5:raise RuntimeError('Screen graphics and 2026 data differ; regenerate the images.')
        for prefix in ('graph','kiosk'):
            p=folder/('%s_%02d.png'%(prefix,i))
            if not p.is_file() or p.open('rb').read(8)!=b'\x89PNG\r\n\x1a\n':raise RuntimeError('A screen image is missing or invalid: '+str(p))
    visibility=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings];frames=sorted(set(t for a in visibility for t in a.GetTimeSamples()))
    if len(frames)!=11 or any([j for j,a in enumerate(visibility) if a.Get(Usd.TimeCode(t))!='invisible']!=[i] for i,t in enumerate(frames)):raise RuntimeError('The monthly display timing is unexpected.')
    clip_path=project/'assets'/'Present_Pedestrians'/'Party_M_0001'/'Motion'/'mobile_stand_m.usd'
    if not clip_path.is_file():raise RuntimeError('The existing male standing motion is missing: '+str(clip_path))
    clipstage=Usd.Stage.Open(str(clip_path),load=Usd.Stage.LoadAll)
    clips=[UsdSkel.Animation(p) for p in clipstage.Traverse() if p.IsA(UsdSkel.Animation)] if clipstage else []
    if len(clips)!=1:raise RuntimeError('The standing motion is incomplete.')
    clip=clips[0];joints=anim.GetJointsAttr().Get()
    if not joints or joints!=clip.GetJointsAttr().Get():raise RuntimeError('The standing motion does not match the visitor skeleton.')
    dest=(anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr());src=(clip.GetTranslationsAttr(),clip.GetRotationsAttr(),clip.GetScalesAttr());times=src[1].GetTimeSamples()
    if len(times)<20 or times[0]!=0 or times[-1]<100 or any(a.Get(Usd.TimeCode(180)) is None for a in dest):raise RuntimeError('The walking or standing clip is incomplete.')
    move=person.GetAttribute('xformOp:translate');pose=move.Get(Usd.TimeCode(180)) if move else None
    if pose is None or (move.Get(Usd.TimeCode(660))-pose).GetLength()>1e-3:raise RuntimeError('The visitor does not stop at the kiosk as expected.')
    stage.Load(sidewalk.GetPath());stage.Load(actor.GetPath())
    roots=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Root)];skeletons=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)];meshes=[p for p in Usd.PrimRange(actor) if p.IsA(UsdGeom.Mesh)]
    if len(roots)!=1 or len(skeletons)!=1 or not meshes:raise RuntimeError('The character mesh or skeleton failed to load.')
    helper=project/'scripts'/'add_casual_walking_people.py'
    if not helper.is_file():raise RuntimeError('The existing sidewalk helper is missing.')
    import importlib.util
    spec=importlib.util.spec_from_file_location('walk_floor',str(helper));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);surface=mod.surface_index(stage,sidewalk)
    floor=surface(pose[0],pose[2]);old=[a.Get(Usd.TimeCode(180)) for a in dest]
    if any(x is None for x in old):raise RuntimeError('The arrival pose is missing.')
    fps=float(stage.GetTimeCodesPerSecond());source_fps=float(clipstage.GetTimeCodesPerSecond());duration=float(times[-1]);before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        def image_material(kind,i):
            path=MARK+'/Looks/%s_%02d'%(kind,i);material=UsdShade.Material.Define(stage,path)
            texture=UsdShade.Shader.Define(stage,path+'/Texture');texture.CreateIdAttr('UsdUVTexture');texture.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath('./assets/Water_Level_Screens_2026/%s_%02d.png'%(kind,i)))
            texture.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('sRGB');texture.CreateOutput('rgb',Sdf.ValueTypeNames.Float3)
            reader=UsdShade.Shader.Define(stage,path+'/UV');reader.CreateIdAttr('UsdPrimvarReader_float2');reader.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');reader.CreateOutput('result',Sdf.ValueTypeNames.Float2)
            texture.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(),'result')
            surface_shader=UsdShade.Shader.Define(stage,path+'/Surface');surface_shader.CreateIdAttr('UsdPreviewSurface');surface_shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(0,0,0));surface_shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).ConnectToSource(texture.ConnectableAPI(),'rgb');surface_shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(1.)
            material.CreateSurfaceOutput().ConnectToSource(surface_shader.ConnectableAPI(),'surface');return material
        def screen(parent,kind,i,x0,x1,y0,y1,z):
            path=parent+'/Readable_%s_%02d'%(kind,i);m=UsdGeom.Mesh.Define(stage,path)
            m.CreatePointsAttr([Gf.Vec3f(x0,y0,z),Gf.Vec3f(x1,y0,z),Gf.Vec3f(x1,y1,z),Gf.Vec3f(x0,y1,z)]);m.CreateFaceVertexCountsAttr([4]);m.CreateFaceVertexIndicesAttr([0,1,2,3]);m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True)
            st=UsdGeom.PrimvarsAPI(m).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex);st.Set([Gf.Vec2f(0,0),Gf.Vec2f(1,0),Gf.Vec2f(1,1),Gf.Vec2f(0,1)])
            UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(image_material(kind,i));a=UsdGeom.Imageable(m.GetPrim()).GetVisibilityAttr();a.Set('inherited' if i==0 else 'invisible')
            for t in frames:a.Set(visibility[i].Get(Usd.TimeCode(t)),Usd.TimeCode(t))
            return m
        for i in range(11):
            screen(BOARD,'graph',i,-200,200,137,367,20)
            screen(KIOSK,'kiosk',i,-60,60,106,188,10)
        # Smoothly blend from the last walking pose into a real standing clip.
        for a in dest:
            for t in a.GetTimeSamples():
                if t>180:a.ClearAtTime(t)
        def smooth(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
        def blend(a,b,u):return type(a)([x*(1-u)+y*u for x,y in zip(a,b)])
        for t in range(182,661,2):
            u=max(0.,(t-210)*source_fps/fps);u=u%(2*duration);u=u if u<=duration else 2*duration-u
            data=[a.Get(Usd.TimeCode(u)) for a in src];alpha=smooth((t-180)/30.)
            if any(v is None for v in data):raise RuntimeError('Standing clip has a missing sample.')
            trans=blend(old[0],data[0],alpha);rots=Vt.QuatfArray([Gf.Slerp(alpha,x,y) for x,y in zip(old[1],data[1])]);scales=blend(old[2],data[2],alpha)
            for a,v in zip(dest,(trans,rots,scales)):a.Set(v,Usd.TimeCode(t))
        # Re-ground the moving standing pose against the actual sidewalk.
        for t in move.GetTimeSamples():
            if t>180:move.ClearAtTime(t)
        move.Set(pose,Usd.TimeCode(180));move.Set(pose,Usd.TimeCode(660))
        skelcache=UsdSkel.Cache();skelcache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate);sq=skelcache.GetSkelQuery(UsdSkel.Skeleton(skeletons[0]));queries=[(p,skelcache.GetSkinningQuery(p),UsdGeom.Mesh(p).GetPointsAttr().Get()) for p in meshes]
        queries=[q for q in queries if q[1] and q[2]]
        if not sq or not queries:raise RuntimeError('Could not evaluate the visitor skin for grounding.')
        for t in range(186,661,6):
            tc=Usd.TimeCode(t);xf=UsdGeom.XformCache(tc);transforms=sq.ComputeSkinningTransforms(tc);ys=[]
            for p,q,original in queries:
                pts=type(original)(original)
                if not q.ComputeSkinnedPoints(transforms,pts,tc):raise RuntimeError('Could not evaluate the visitor feet at frame '+str(t))
                matrix=xf.GetLocalToWorldTransform(p);ys.append(min(matrix.Transform(pt)[1] for pt in pts))
            actual=move.Get(tc);adjusted=type(pose)(actual[0],actual[1]+floor-min(ys),actual[2]);move.Set(adjusted,tc)
        prim=stage.GetPrimAtPath(MARK);prim.CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Readable static textures selected by the 2026 month keys. Visitor uses the project ActorCore standing motion; walking entry is preserved.')
    except Exception as exc:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Both displays now use clear typography and the graph has a label under each month.')
    print('The visitor transitions to the matching standing motion with feet re-grounded. Play and review before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage())
