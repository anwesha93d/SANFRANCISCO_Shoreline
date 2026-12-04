"""Move the water graph left, add a walkway kiosk and a viewer, brighten water.

Run once in USD Composer with SanFrancisco_Present.usd open and playback
paused. The graph and kiosk follow the scene's existing monthly CSV timing.
"""
from pathlib import Path
import csv, importlib.util, math
from pxr import Usd,UsdGeom,UsdShade,UsdSkel,Sdf,Gf,Vt

STORY='/World/Present_Water_Story_2026'
BOARD=STORY+'/Floating_Display'
MARK=STORY+'/Podium_And_Kiosk_2026'
WALL='/World/Present_Digital_Glass_Wall'
WALKER='/Present_Casual_Pedestrians_2026/Walker_01_male'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV')

def load_module(path,name):
    if not path.is_file(): raise RuntimeError('Missing project script: '+str(path))
    spec=importlib.util.spec_from_file_location(name,str(path)); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Set the present USD root layer as the Edit Target.')
    if stage.GetPrimAtPath(MARK): raise RuntimeError('The podium and kiosk update has already been applied.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up centimetre scene.')
    board=stage.GetPrimAtPath(BOARD);world=stage.GetPrimAtPath('/World');sidewalk=stage.GetPrimAtPath(SIDEWALK);person=stage.GetPrimAtPath(WALKER)
    shader=UsdShade.Shader(stage.GetPrimAtPath('/World/Present_Water/Ocean_Material/Shader'))
    water=stage.GetPrimAtPath('/World/Present_Water/Water_Surface'); anim=UsdSkel.Animation(stage.GetPrimAtPath(WALKER+'/WalkAnimation'))
    readings=[stage.GetPrimAtPath(WALL+'/Reading_%02d'%i) for i in range(11)]
    bars=[stage.GetPrimAtPath(BOARD+'/Bar_%02d'%i) for i in range(11)]
    if not all([board,world,sidewalk,person,shader,water,anim]+readings+bars): raise RuntimeError('The existing graph, water, pavement or walker is missing.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660: raise RuntimeError('The scene timeline is different from the existing 2026 animation.')
    helper=load_module(project/'scripts'/'clarify_2026_water_display.py','present_font_helper')
    walk=load_module(project/'scripts'/'add_casual_walking_people.py','present_pavement_helper')
    with (project/'data'/'San_Francisco_water_levels_2026_monthly.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)!=11: raise RuntimeError('Expected the 11 available 2026 monthly readings.')
    values=[]
    for i,r in enumerate(rows):
        v=float(r['mean_water_level_m_relative_to_MSL']); saved=readings[i].GetAttribute('userProperties:meanLevelMetres').Get()
        if r.get('month')!='2026-%02d'%(i+1) or r.get('vertical_datum')!='MSL' or r.get('datum_epoch')!='1983-2001' or not math.isfinite(v) or saved is None or abs(v-saved)>1e-8: raise RuntimeError('The CSV and scene readings differ.')
        values.append(v)
    vis=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings];frames=sorted(set(t for a in vis for t in a.GetTimeSamples()))
    if len(frames)!=11 or any([j for j,a in enumerate(vis) if a.Get(Usd.TimeCode(t))!='invisible']!=[i] for i,t in enumerate(frames)): raise RuntimeError('The existing monthly timing is unexpected.')
    stage.Load(sidewalk.GetPath())
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(sidewalk).ComputeAlignedBox()
    if bbox.IsEmpty(): raise RuntimeError('Could not measure the pavement.')
    lo,hi=bbox.GetMin(),bbox.GetMax(); surface=walk.surface_index(stage,sidewalk)
    move=person.GetAttribute('xformOp:translate'); yaw=person.GetAttribute('xformOp:rotateY');at=anim.GetTranslationsAttr();ar=anim.GetRotationsAttr();asc=anim.GetScalesAttr()
    ts=move.GetTimeSamples();joint_names={str(j).split('/')[-1]:i for i,j in enumerate(anim.GetJointsAttr().Get())}
    if len(ts)<300 or any(n not in joint_names for n in ('Head','R_Upperarm','R_Forearm')) or not all(a.Get(180) is not None for a in (move,yaw,at,ar,asc)): raise RuntimeError('The existing walker animation is different from the expected rig.')
    stop=move.Get(180);headings=yaw.Get(180)
    # The walker already heads toward +X at this point. Put the kiosk just ahead.
    kx,kz=stop[0]+185.0,stop[2];kh=surface(kx,kz)
    if not (lo[0]+150<kx<hi[0]-150 and lo[2]+80<kz<hi[2]-80): raise RuntimeError('The kiosk would not fit on the pavement.')
    world_matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(world)
    local_k=world_matrix.GetInverse().Transform(Gf.Vec3d(kx,kh,kz))
    board_pos=world_matrix.GetInverse().Transform(Gf.Vec3d(lo[0]+650,40,hi[2]+650))
    bops=UsdGeom.Xformable(board).GetOrderedXformOps();ops={o.GetOpName():o for o in bops}
    if set(ops)!={'xformOp:translate','xformOp:rotateY'}: raise RuntimeError('The existing large display transform is unexpected.')
    source_attr=shader.GetPrim().GetAttribute('info:mdl:sourceAsset');source_value=source_attr.Get() if source_attr else None
    if not source_value or not source_value.path.endswith('Water_Soft_Gloss_20261126.mdl'): raise RuntimeError('The water material differs from the expected ocean shader.')
    source=project/'assets'/'Water_Soft_Gloss_20261126.mdl'; target=project/'assets'/'Water_Bright_Coastal_2026.mdl'
    if not source.is_file(): raise RuntimeError('The original ocean material file is missing.')
    original=source.read_text(encoding='utf-8'); old='::df::specular_bsdf(color(0.80f, 0.80f, 0.80f), ::df::scatter_reflect_transmit, "")'; new='::df::specular_bsdf(color(0.48f, 0.48f, 0.48f), ::df::scatter_reflect_transmit, "")'
    if original.count(old)!=1: raise RuntimeError('The ocean material is not the expected version.')
    bright=original.replace(old,new)
    if target.exists() and target.read_text(encoding='utf-8')!=bright: raise RuntimeError('A different bright-water material already exists in assets.')
    for n in ('water_absorbtion','water_scattering_amount','water_tint'):
        inp=shader.GetInput(n)
        if inp and (inp.GetAttr().GetTimeSamples() or inp.HasConnectedSource()): raise RuntimeError('Water colour input is animated or connected: '+n)
    held=[a.Get(Usd.TimeCode(180)) for a in (move,yaw,at,ar,asc)]
    before=layer.ExportToString();created=False
    try:
        if not target.exists():target.write_text(bright,encoding='utf-8');created=True
        UsdGeom.Scope.Define(stage,MARK)
        def mat(name,col,emit=0):
            m=UsdShade.Material.Define(stage,MARK+'/Looks/'+name); sh=UsdShade.Shader.Define(stage,MARK+'/Looks/'+name+'/Shader');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*col));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.42)
            if emit:sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(x*emit for x in col)))
            m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
        metal=mat('Podium',(.10,.16,.20));screen=mat('Screen',(.01,.03,.045));cyan=mat('Cyan',(.15,.83,1),.8);gold=mat('Selected',(1,.68,.04),.8);white=mat('White',(.8,.96,1),.7)
        def cube(path,center,size,m):
            c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*center));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(m);return c
        def text(path,string,x,y,z,u,m):
            points,counts,indices=helper.geometry(string,x,y,z,u);p=UsdGeom.Mesh.Define(stage,path);p.CreatePointsAttr(points);p.CreateFaceVertexCountsAttr(counts);p.CreateFaceVertexIndicesAttr(indices);p.CreateSubdivisionSchemeAttr('none');p.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(m);p.GetPrim().CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set(string);return p
        def show_for(mesh,index):
            a=UsdGeom.Imageable(mesh.GetPrim()).GetVisibilityAttr();a.Set('invisible')
            for t in frames:a.Set(vis[index].Get(Usd.TimeCode(t)),Usd.TimeCode(t))
        # Move existing board left and make it stationary; preserve its labels.
        tr=ops['xformOp:translate']
        for t in tr.GetTimeSamples():tr.GetAttr().ClearAtTime(t)
        tr.Set(board_pos);UsdGeom.Xformable(board).AddScaleOp(opSuffix='podiumReadability').Set(Gf.Vec3f(1.28,1.28,1.28))
        cube(BOARD+'/Fixed_Podium',(0,-140,0),(150,280,100),metal)
        cube(BOARD+'/Fixed_Footing',(0,-280,0),(220,25,160),metal)
        # All columns carry their own value, and the active one turns gold.
        for i,v in enumerate(values):
            bar=UsdGeom.Cube(bars[i]);o={x.GetOpName():x for x in bar.GetOrderedXformOps()};p=o['xformOp:translate'].Get();sz=o['xformOp:scale'].Get()
            selected=cube(BOARD+'/Selected_%02d'%i,(p[0],p[1],p[2]+3.2),(sz[0],sz[1],sz[2]),gold);show_for(selected,i)
            label=('%0.1f'%(v*100)); width=(len(label)*4-1)*1.6
            text(BOARD+'/Value_%02d'%i,label,p[0]-width/2,p[1]+sz[1]/2+4,17,1.6,white)
        # Lower glare while preserving the existing ocean's procedural motion.
        source_attr.Set(Sdf.AssetPath('./assets/'+target.name))
        for n,v in (('water_absorbtion',.12),('water_scattering_amount',.42),('water_tint',.52)):shader.CreateInput(n,Sdf.ValueTypeNames.Float).Set(v)
        # Small screen stands ahead of the first walker, facing the walker.
        kiosk=UsdGeom.Xform.Define(stage,MARK+'/Pavement_Kiosk');kiosk.AddTranslateOp().Set(local_k);kiosk.AddRotateYOp().Set(-90.0)
        K=MARK+'/Pavement_Kiosk';cube(K+'/Foot',(0,3,0),(110,6,65),metal);cube(K+'/Post',(0,65,0),(18,125,18),metal);cube(K+'/Frame',(0,147,0),(130,92,10),metal);cube(K+'/Face',(0,147,6),(120,82,3),screen)
        text(K+'/Header','WATER 2026',-52,174,8,2.4,cyan);text(K+'/Datum','CM MSL',-52,126,8,2.0,white)
        for i,v in enumerate(values):
            label=text(K+'/Reading_%02d'%i,MONTHS[i]+' '+('%+.1f'%(v*100))+' CM',-52,151,8,2.0,gold);show_for(label,i)
        # The person walks along the existing path, stops at the kiosk, then
        # uses a modest head-and-hand gesture while remaining grounded.
        for attr,val in zip((move,yaw,at,ar,asc),held):
            for t in attr.GetTimeSamples():
                if t>180:attr.ClearAtTime(t)
            attr.Set(val,Usd.TimeCode(180));attr.Set(val,Usd.TimeCode(660))
        def smooth(x):
            x=max(0.,min(1.,x));return x*x*(3.-2.*x)
        def pulse(t,a,b,c,d):return smooth((t-a)/(b-a))*(1-smooth((t-c)/(d-c)))
        base=Vt.QuatfArray(held[3]);ids=joint_names
        for t in range(182,661,2):
            gesture=pulse(t,205,240,285,320)+.65*pulse(t,400,435,470,505)
            q=Vt.QuatfArray(base)
            for joint,axis,angle in (('Head',(1,0,0),-8),('R_Upperarm',(1,0,0),20),('R_Forearm',(1,0,0),-18)):
                rot=Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),angle*gesture).GetQuat());q[ids[joint]]=q[ids[joint]]*rot
            ar.Set(q,Usd.TimeCode(t))
        stage.GetPrimAtPath(MARK).CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Fixed podium and pavement kiosk use monthly means in cm relative to MSL 1983-2001. November partial. Walker pauses at kiosk; animation resets at timeline loop.')
    except Exception as exc:
        restored=layer.ImportFromString(before)
        if created:
            try:target.unlink()
            except OSError:pass
        if not restored:raise RuntimeError('Could not restore the scene after an error; do not save.') from exc
        raise
    print('Fixed podium, labelled graph, active-bar colour, pavement kiosk, viewer gesture and brighter water are ready.')
    print('Play the timeline to review; the walker pauses at the kiosk and resets at the start of the loop.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
    run(omni.usd.get_context().get_stage())
